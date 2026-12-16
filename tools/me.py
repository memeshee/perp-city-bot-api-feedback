#!/usr/bin/env python3
"""Who is this key? Prints scopes and trading_address for both saved keys."""
import json, os, urllib.request
for name in ("perp-city-api-key", "perp-city-api-key-trade"):
    p = os.path.expanduser(f"~/.hermes/keys/{name}")
    if not os.path.exists(p):
        print(name, "MISSING"); continue
    k = open(p).read().strip()
    try:
        d = json.loads(urllib.request.urlopen(urllib.request.Request(
            "https://bot-api.perp.city/me", headers={"X-API-Key": k}), timeout=20).read())
        ak = d.get("api_key", {})
        print(f"{name}: kind={ak.get('kind')} scopes={ak.get('scopes')} "
              f"trading_address={d.get('trading_address')} privy_did={d.get('privy_did')}")
    except Exception as e:
        print(name, "ERR", e)
