#!/usr/bin/env python3
"""Hourly snapshot of Perp City marks -> data/marks.jsonl (one line per run).
Read-only; gives signal history before trading is unblocked."""
import json, os, time, urllib.request
KEY = open(os.path.expanduser("~/.hermes/keys/perp-city-api-key")).read().strip()
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "marks.jsonl")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

def get(p):
    return json.loads(urllib.request.urlopen(urllib.request.Request(
        "https://bot-api.perp.city"+p, headers={"X-API-Key": KEY}), timeout=25).read())

d = get("/markets?has_liquidity=true&limit=100")
row = {"ts": int(time.time())}
for m in d.get("items", []):
    t = m.get("ticker") or m.get("symbol") or m.get("perp_address")
    try:
        row[t] = {"mark": round(float(m.get("mark_price") or 0), 8),
                  "fund": round(float(m.get("funding_rate_per_day") or 0), 8),
                  "oi": float(m.get("open_interest_long") or 0) + float(m.get("open_interest_short") or 0),
                  "cap_l": float(m.get("capacity_long") or 0), "cap_s": float(m.get("capacity_short") or 0)}
    except Exception:
        continue
with open(OUT, "a") as f:
    f.write(json.dumps(row) + "\n")
print(f"snapshot {len(row)-1} markets -> {OUT}")
