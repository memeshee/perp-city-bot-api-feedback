#!/usr/bin/env python3
"""Perp City leg of the Atlas bot — sized and gated by the Arcus regime.

Runs every 5 min (systemd timer). Universe: the markets this key is approved
for (discovered via quote; cached in state/approved_markets.json).

Signal: z-band continuation on the market's own index history, 72h window,
resampled to 15-min buckets (so 1-min and 15-min feeds give the same z):
  long  when z >= +2.0, short when z <= -2.0 (trade WITH the stretch),
  exit when z reverts to within 0.3 of zero.
Risk: stop -20% price move, time stop 24h, z-exit only after 90s held.
Shared regime: reads ~/arcus-terminal/state/vibe.json (RISK-OFF allows SHORT
signals only, RISK-ON allows LONG only, NEUTRAL both).

Competition mode (Perp City pre-launch competition, 18 Dec 2026 - 12 Jan 2027):
1 XP per $1 notional traded, trades under $5 notional or held under 60 s earn
nothing, and the weekly featured market pays 2 XP per $1. Week 1 (to Tue 22 Dec
23:59 UTC): ELON-POSTS. While that week runs, ELON-POSTS is scanned first at a
lower z threshold (0.5) with 3x leverage, and any position in another market is
flattened to free the single slot ("focus-switch"). ELON-POSTS long capacity is
0, so only SHORT entries are taken there.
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

# --- competition / featured-market focus (week 1: to Tue 22 Dec 23:59 UTC) ---
COMP_FEATURED = "ELON-POSTS"
COMP_FEATURED_UNTIL = dt.datetime(2026, 12, 22, 23, 59, tzinfo=dt.timezone.utc)
FOCUS_ENTRY_Z = 0.5
FOCUS_MARGIN = 10.0
FOCUS_LEVERAGE = 3.0   # quote OK at 3x, 5x -> MarginRatioTooLow ($30 notional)
MIN_HOLD_S = 90        # competition: <60s closed trades earn no XP


def focus_markets() -> list[str]:
    if dt.datetime.now(dt.timezone.utc) <= COMP_FEATURED_UNTIL:
        return [COMP_FEATURED]
    return []


def creds():
    return json.load(open(CREDS))


def api_get(path: str, key: str):
    last = None
    for i in range(4):
        try:
            req = urllib.request.Request(BASE + path, headers={"X-API-Key": key})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 429:
                time.sleep(3 + 4 * i)
                continue
            raise
    raise last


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


# Approved for the atlas-perp-cli3 key (quote matrix 17 Dec). ELON-POSTS is
# long-capacity 0, so discovery by --long quote misses it; keep the list static.
APPROVED = ["CHINA-PC", "ELON-POSTS", "ELY", "HOODREV", "HORMUZ-TRANSITS", "IMI",
            "IRAN-PC", "MAGNETO", "MANDEB-TRANSITS", "PKMN-RWA", "TRUMP-POSTS"]


def approved_markets(key: str) -> list[str]:
    return list(APPROVED)


def zscore(ticker: str, key: str, ttl: float = 600.0) -> tuple[float, float, int]:
    """72h z-score of the index, resampled to 15-min buckets (cached 10 min).

    /history caps one response at 1000 rows; high-frequency tickers (1-min
    updates) would otherwise return only the first ~16h of the window and give
    a stale z. Page 6h windows, then keep the last value per 15-min bucket.
    """
    cpath = os.path.join(STATE_DIR, "perp_zcache.json")
    try:
        cache = json.load(open(cpath))
    except Exception:
        cache = {}
    c = cache.get(ticker)
    if c and time.time() - float(c.get("ts") or 0) < ttl:
        return float(c["z"]), float(c["idx"]), int(c["n"])
    now = dt.datetime.now(dt.timezone.utc)
    cur = now - dt.timedelta(hours=Z_WINDOW_H)
    pts: list[tuple[str, float]] = []
    while cur < now:
        nxt = min(now, cur + dt.timedelta(hours=6))
        h = api_get(f"/markets/{ticker}/history?limit=1000&start_time="
                    f"{cur.strftime('%Y-%m-%dT%H:%M:%SZ')}&end_time={nxt.strftime('%Y-%m-%dT%H:%M:%SZ')}", key)
        for x in h.get("items", []):
            if x.get("index_x96"):
                pts.append((x["ts"], int(x["index_x96"]) / 2 ** 96))
        cur = nxt
        time.sleep(0.1)
    if not pts:
        res = (0.0, 0.0, 0)
    else:
        pts.sort()
        buckets: dict[str, float] = {}
        for t, val in pts:
            k = t[:14] + f"{int(t[14:16]) // 15 * 15:02d}"
            buckets[k] = val
        v = [buckets[k] for k in sorted(buckets)]
        if len(v) < 20:
            res = (0.0, (v[-1] if v else 0.0), len(v))
        else:
            mean = statistics.fmean(v)
            sd = statistics.pstdev(v) or 1e-12
            res = ((v[-1] - mean) / sd, v[-1], len(v))
    cache[ticker] = {"ts": time.time(), "z": res[0], "idx": res[1], "n": res[2]}
    try:
        json.dump(cache, open(cpath, "w"))
    except Exception:
        pass
    return res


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
    focus_active = focus_markets()

    # 1. Manage existing positions
    positions = open_positions(addr, key)
    if positions:
        mk = {m["ticker"]: m for m in api_get("/markets?limit=200", key)["items"] if m.get("ticker")}
        for p in positions:
            ticker = next((t for t, m in mk.items() if m.get("perp_address") == p.get("perp_address")), None)
            if not ticker:
                continue
            z, idx, n = zscore(ticker, key)
            mark = float(mk[ticker].get("mark_price") or 0)
            entry = float(p.get("spot_price") or 0) or mark
            is_long = bool(p.get("is_long"))
            pnl_pct = (mark / entry - 1) * (1 if is_long else -1)
            age_s = time.time() - float(p.get("open_timestamp") or time.time())
            age_h = age_s / 3600
            why = None
            if focus_active and ticker not in focus_active:
                why = "focus-switch"
            elif age_s < MIN_HOLD_S:
                pass  # inside the 60s no-XP window: only a stop may fire
                if pnl_pct <= -SL_PCT:
                    why = f"stop {pnl_pct*100:+.1f}%"
            elif is_long and z <= EXIT_Z:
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

    # 2. Look for entries — featured (2 XP) market first, relaxed threshold
    score, regime = load_vibe()
    bal = usdc_balance(addr)
    if bal >= 0 and bal < MARGIN + 1.0:
        log({"event": "no-cash", "balance": bal, "regime": regime})
        return 0
    approved = approved_markets(key)
    mk = {m["ticker"]: m for m in api_get("/markets?limit=200", key)["items"] if m.get("ticker")}
    focus = [t for t in focus_active if t in approved and t in mk]
    others = sorted([t for t in approved if t not in focus],
                    key=lambda t: -float(mk.get(t, {}).get("liquidity") or 0))[:4]
    cool = load_cooldown()

    def scan(tickers: list[str], thr: float, is_focus: bool):
        local_best = None
        for t in tickers:
            if time.time() - float(cool.get(t, 0)) < COOLDOWN_S:
                log({"event": "cooldown", "ticker": t, "age_min": round((time.time() - cool[t]) / 60, 1)})
                continue
            z, idx, n = zscore(t, key)
            if abs(z) < thr:
                log({"event": "scan", "ticker": t, "z": round(z, 2), "n": n, "focus": is_focus})
                continue
            side = "long" if z > 0 else "short"
            if is_focus and side == "long":
                # ELON-POSTS long capacity is 0 -> quote = PriceImpactTooHigh
                log({"event": "skip-focus-long", "ticker": t, "z": round(z, 2)})
                continue
            if regime == "RISK-OFF" and side == "long":
                log({"event": "skip-regime", "ticker": t, "z": round(z, 2), "regime": regime, "score": score})
                continue
            if regime == "RISK-ON" and side == "short":
                log({"event": "skip-regime", "ticker": t, "z": round(z, 2), "regime": regime, "score": score})
                continue
            cand = (abs(z), t, side, z)
            if local_best is None or cand[0] > local_best[0]:
                local_best = cand
        return local_best

    best = scan(focus, FOCUS_ENTRY_Z, True)
    if best is None:
        best = scan(others, ENTRY_Z, False)
    if not best:
        log({"event": "no-entry", "regime": regime, "score": round(score, 2), "balance": bal,
             "focus": focus_active})
        return 0
    _, t, side, z = best
    is_focus = t in focus
    margin = FOCUS_MARGIN if is_focus else MARGIN
    levy = FOCUS_LEVERAGE if is_focus else LEVERAGE
    args = ["open", "--market", t, ("--long" if side == "long" else "--short"),
            "--margin", str(margin), "--leverage", str(levy), "--slippage", str(SLIPPAGE), "--json"]
    if a.dry:
        log({"event": "would_open", "ticker": t, "side": side, "z": round(z, 2),
             "margin": margin, "leverage": levy, "focus": is_focus})
        return 0
    rc, out = cli(*args)
    log({"event": "open", "ticker": t, "side": side, "z": round(z, 2), "margin": margin,
         "leverage": levy, "regime": regime, "focus": is_focus, "rc": rc, "out": out[:500]})
    return 0


if __name__ == "__main__":
    sys.exit(main())
