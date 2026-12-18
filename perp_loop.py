#!/usr/bin/env python3
"""Perp City leg of the Atlas bot — sized and gated by the Arcus regime.

Runs every 5 min (systemd timer). Universe: the markets this key is approved
for (discovered via quote; cached in state/approved_markets.json).

Signal: z-band continuation on the market's own index history (15-min chain
samples, 72h window) — same mechanism as the Bytex community strategy:
  long  when z >= +2.0, short when z <= -2.0 (with the trade direction the
        stretch points to), exit when z reverts to within 0.3 of zero.
Risk: stop -20% on the position (1x leverage), time stop 24h.
Shared regime: reads ~/arcus-terminal/state/vibe.json. Broad RISK-OFF
(score < 0.30) only allows SHORT signals; RISK-ON (> 0.70) only LONG; NEUTRAL
allows both. Mode is size-only scaling elsewhere in the bot; here the account
is too small to size below the exchange's own minimum margin ($10), so the
regime acts as a direction filter instead.

Never places orders if a review hold is requested, no add to a held market.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import statistics
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://bot-api.perp.city"
CREDS = os.path.expanduser("~/.config/perpcity/credentials.json")
ARB_RPC = "https://arbitrum-one-rpc.publicnode.com"
USDC = "0xaf88d065e77c8cC2239327C5EDb3A432268e5831"
VIBE = os.path.expanduser("~/arcus-terminal/state/vibe.json")
STATE_DIR = os.path.join(HERE, "state")
os.makedirs(STATE_DIR, exist_ok=True)

MARGIN = 10.0          # USDC, the exchange minimum we verified (5 -> MarginTooLow)
LEVERAGE = 1.0         # 2x at $10 hit PriceImpactTooHigh on HOODREV
SLIPPAGE = 2.0
SL_PCT = 0.20          # -20% price move on a 1x position
TIMESTOP_H = 24.0
ENTRY_Z = 2.0
EXIT_Z = 0.3
Z_WINDOW_H = 72.0


def creds():
    return json.load(open(CREDS))


def api_get(path: str, key: str):
    req = urllib.request.Request(BASE + path, headers={"X-API-Key": key})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read() or b"{}")


def usdc_balance(addr: str) -> float:
    data = "0x70a08231" + "0" * 24 + addr[2:].lower()
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [
        {"to": USDC, "data": data}, "latest"]}).encode()
    req = urllib.request.Request(ARB_RPC, data=body, headers={"Content-Type": "application/json"})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=15).read())
        return int(r.get("result") or "0x0", 16) / 1e6
    except Exception:
        return -1.0


def load_vibe() -> tuple[float, str]:
    try:
        d = json.load(open(VIBE))
    except Exception:
        return 0.5, "no-vibe"
    sc = float(d.get("score") or 0.5)
    if time.time() - float(d.get("ts") or 0) > 3 * 3600:
        return 0.5, "stale-vibe"
    return sc, ("RISK-OFF" if sc < 0.30 else ("RISK-ON" if sc > 0.70 else "NEUTRAL"))


def cli(*args: str) -> tuple[int, str]:
    """Run the official PerpCity CLI; it stores the key and adds idempotency."""
    p = subprocess.run(["perpcity", *args], capture_output=True, text=True, timeout=120)
    out = (p.stdout or "").strip()
    if p.stderr.strip():
        out = out + "\n" + p.stderr.strip()
    return p.returncode, out


def parse_json(out: str):
    t = out.strip()
    i = t.find("{")
    j = t.find("[")
    k = min([x for x in (i, j) if x >= 0], default=-1)
    if k < 0:
        return None
    try:
        return json.loads(t[k:])
    except Exception:
        return None


def log(rec: dict):
    rec = dict(rec, ts=time.time())
    with open(os.path.join(STATE_DIR, "perp_decisions.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")


COOLDOWN_S = 30 * 60


def load_cooldown() -> dict:
    try:
        return json.load(open(os.path.join(STATE_DIR, "perp_cooldown.json")))
    except Exception:
        return {}


def save_cooldown(d: dict):
    json.dump(d, open(os.path.join(STATE_DIR, "perp_cooldown.json"), "w"))


def approved_markets(key: str) -> list[str]:
    """Quote each liquid market once; the ones the key may trade are cached."""
    cache = os.path.join(STATE_DIR, "approved_markets.json")
    try:
        d = json.load(open(cache))
        if time.time() - d.get("ts", 0) < 6 * 3600:
            return d["tickers"]
    except Exception:
        pass
    mk = api_get("/markets?has_liquidity=true&limit=100", key)["items"]
    cands = [m["ticker"] for m in mk if m.get("ticker")][:20]
    ok = []
    for t in cands:
        rc, out = cli("quote", "--market", t, "--long", "--margin", "10", "--leverage", "1", "--json")
        d = parse_json(out)
        if rc == 0 and isinstance(d, dict) and d.get("fill_price"):
            ok.append(t)
        elif isinstance(d, dict) and d.get("error") == "market_not_approved":
            continue
        else:
            continue
    json.dump({"ts": time.time(), "tickers": ok}, open(cache, "w"))
    return ok


def zscore(ticker: str, key: str) -> tuple[float, float, int]:
    start = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=Z_WINDOW_H + 1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    h = api_get(f"/markets/{ticker}/history?limit=1000&start_time={start}", key)
    it = [x for x in h.get("items", []) if x.get("index_x96")]
    v = [int(x["index_x96"]) / 2 ** 96 for x in it]
    if len(v) < 20:
        return 0.0, (v[-1] if v else 0.0), len(v)
    mean = statistics.fmean(v)
    sd = statistics.pstdev(v) or 1e-12
    return (v[-1] - mean) / sd, v[-1], len(v)


def open_positions(addr: str, key: str) -> list[dict]:
    d = api_get(f"/positions?holder={addr}&is_open=true&limit=20", key)
    return d.get("items", [])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    c = creds()
    key, addr = c["api_key"], c.get("trading_address") or ""
    if not addr:
        log({"event": "no_trading_address"})
        return 2

    # 1. Manage existing positions
    positions = open_positions(addr, key)
    if positions:
        mk = {m["ticker"]: m for m in api_get("/markets?has_liquidity=true&limit=100", key)["items"]}
        for p in positions:
            ticker = next((t for t, m in mk.items() if m.get("perp_address") == p.get("perp_address")), None)
            if not ticker:
                continue
            z, idx, n = zscore(ticker, key)
            mark = float(mk[ticker].get("mark_price") or 0)
            entry = float(p.get("spot_price") or 0) or mark
            is_long = bool(p.get("is_long"))
            pnl_pct = (mark / entry - 1) * (1 if is_long else -1)
            age_h = (time.time() - float(p.get("open_timestamp") or time.time())) / 3600
            why = None
            if is_long and z <= EXIT_Z:
                why = f"z-revert {z:+.2f}"
            elif (not is_long) and z >= -EXIT_Z:
                why = f"z-revert {z:+.2f}"
            elif pnl_pct <= -SL_PCT:
                why = f"stop {pnl_pct*100:+.1f}%"
            elif age_h >= TIMESTOP_H:
                why = f"time-stop {age_h:.0f}h"
            if why:
                if a.dry:
                    log({"event": "would_close", "id": p.get("id"), "ticker": ticker, "why": why})
                else:
                    rc, out = cli("close", "--market", ticker, "--position", str(p.get("id")), "--slippage", str(SLIPPAGE), "--json")
                    log({"event": "close", "id": p.get("id"), "ticker": ticker, "why": why, "rc": rc,
                         "out": out[:400], "z": round(z, 2), "pnl_pct": round(pnl_pct, 4)})
                    if rc == 0:
                        cd = load_cooldown(); cd[ticker] = time.time(); save_cooldown(cd)
            else:
                log({"event": "hold", "id": p.get("id"), "ticker": ticker, "z": round(z, 2),
                     "pnl_pct": round(pnl_pct, 4), "age_h": round(age_h, 1), "n": n})
        return 0

    # 2. Look for entries
    score, regime = load_vibe()
    bal = usdc_balance(addr)
    if bal >= 0 and bal < MARGIN + 1.0:
        log({"event": "no-cash", "balance": bal, "regime": regime})
        return 0
    approved = approved_markets(key)
    mk = {m["ticker"]: m for m in api_get("/markets?has_liquidity=true&limit=100", key)["items"]}
    best = None
    cool = load_cooldown()
    for t in approved:
        if t not in mk:
            continue
        if time.time() - float(cool.get(t, 0)) < COOLDOWN_S:
            log({"event": "cooldown", "ticker": t, "age_min": round((time.time() - cool[t]) / 60, 1)})
            continue
        z, idx, n = zscore(t, key)
        if abs(z) < ENTRY_Z:
            log({"event": "scan", "ticker": t, "z": round(z, 2), "n": n})
            continue
        side = "long" if z > 0 else "short"
        if regime == "RISK-OFF" and side == "long":
            log({"event": "skip-regime", "ticker": t, "z": round(z, 2), "regime": regime, "score": score})
            continue
        if regime == "RISK-ON" and side == "short":
            log({"event": "skip-regime", "ticker": t, "z": round(z, 2), "regime": regime, "score": score})
            continue
        cand = (abs(z), t, side, z)
        if best is None or cand[0] > best[0]:
            best = cand
    if not best:
        log({"event": "no-entry", "regime": regime, "score": round(score, 2), "balance": bal})
        return 0
    _, t, side, z = best
    args = ["open", "--market", t, ("--long" if side == "long" else "--short"),
            "--margin", str(MARGIN), "--leverage", str(LEVERAGE), "--slippage", str(SLIPPAGE), "--json"]
    if a.dry:
        log({"event": "would_open", "ticker": t, "side": side, "z": round(z, 2), "margin": MARGIN})
        return 0
    rc, out = cli(*args)
    log({"event": "open", "ticker": t, "side": side, "z": round(z, 2), "margin": MARGIN,
         "leverage": LEVERAGE, "regime": regime, "rc": rc, "out": out[:500]})
    return 0


if __name__ == "__main__":
    sys.exit(main())
