# /markets list key is `items`, and `has_liquidity` is only discoverable in the OpenAPI JSON

Severity: normal
Area: docs / API

## Steps to reproduce

1. `GET /markets` → response keys: `offset, total, limit, items, has_more`.
2. Read the Swagger summary "List Markets" — it does not name the list key.

## Expected

A client written from the docs finds the array without inspecting the raw JSON.

## Actual

The array is `items` (not `markets`, not `data`). A client that looks for
`markets` gets an empty list while `total = 69`. `has_liquidity` works
(69 total → 31 true / 38 false) but its semantics ("what counts as liquidity?")
are undocumented.

## Evidence

`tools/out/markets.out`.

## Environment

bot-api.perp.city, API v2.1.0, 2026-12-16.
