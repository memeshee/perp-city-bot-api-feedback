#!/usr/bin/env python3
"""Health + server time + indexed head, to see what 'lag_seconds' refers to."""
import json, urllib.request
for p in ("/health", "/time", "/height"):
    try:
        print(p, urllib.request.urlopen("https://bot-api.perp.city"+p, timeout=15).read().decode()[:200])
    except Exception as e:
        print(p, "ERR", e)
