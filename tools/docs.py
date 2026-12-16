#!/usr/bin/env python3
"""Which documentation endpoints actually return something machine-readable?"""
import urllib.request
for p in ("/docs", "/docs/json", "/docs-json", "/api/docs", "/openapi.json", "/developer"):
    try:
        r = urllib.request.urlopen("https://bot-api.perp.city"+p, timeout=15)
        print(f"{p:16} {r.status} {r.headers.get('content-type')} {len(r.read())} bytes")
    except urllib.error.HTTPError as e:
        print(f"{p:16} {e.code} {e.reason}")
    except Exception as e:
        print(f"{p:16} ERR {e}")
