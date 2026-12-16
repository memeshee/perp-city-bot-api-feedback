#!/usr/bin/env python3
"""Market list shape, has_liquidity filter, and zero-capacity rows."""
import json, urllib.request
k = open("/home/kiter/.hermes/keys/perp-city-api-key").read().strip()
def get(q):
    return json.loads(urllib.request.urlopen(urllib.request.Request(
        "https://bot-api.perp.city"+q, headers={"X-API-Key": k}), timeout=20).read())
for q in ("/markets", "/markets?has_liquidity=true", "/markets?has_liquidity=false"):
    d = get(q); print(f"{q:32} total={d['total']:3d} items={len(d['items']):3d} keys={sorted(d.keys())}")
d = get("/markets?has_liquidity=true&limit=100")
z = [m for m in d["items"] if float(m.get("capacity_long") or 0) == 0
     and float(m.get("capacity_short") or 0) == 0]
print("has_liquidity=true but capacity_long=0 AND capacity_short=0:", len(z))
for m in z:
    print("  ", m["ticker"], m["perp_address"], "card_label=", m.get("card_label"))
