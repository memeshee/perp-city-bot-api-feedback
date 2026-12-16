#!/usr/bin/env python3
"""Ask for a quote on ELON-POSTS with the current key: shows the exact error."""
import json, sys, urllib.request
key = open(sys.argv[1] if len(sys.argv) > 1 else
           "/home/kiter/.hermes/keys/perp-city-api-key-trade").read().strip()
body = json.dumps({"perp_address": "0x1dbfa6c12f242ed8c43f1ba4ac20f7f7f72ae621",
                   "is_long": True, "margin": 5, "leverage": 2}).encode()
req = urllib.request.Request("https://bot-api.perp.city/trade/quote", data=body, method="POST",
                             headers={"X-API-Key": key, "Content-Type": "application/json"})
try:
    print("200", urllib.request.urlopen(req, timeout=20).read()[:300].decode())
except urllib.error.HTTPError as e:
    print(e.code, e.read().decode()[:300])
