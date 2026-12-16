# A read-only key gets 409 `no_trading_address` from /me/positions, not 403 `insufficient_scope`

Severity: normal
Area: API

## Steps to reproduce

1. Use the developer key (`scopes: ["read"]`).
2. `GET /me/positions`.

## Expected

The same `403 insufficient_scope` that `/trade/quote` returns, because the key
cannot trade (and therefore has no positions to list).

## Actual

`409 {"error":{"code":"no_trading_address","message":"This API key is not bound to
a trading account. Keys minted via Privy for a user with a smart wallet are; pass
holder= to /positions instead."}}`

Two different errors for the same root cause; a client that switches on `403`
to prompt "mint a trade key" will mis-handle this and think it needs a wallet
parameter instead.

## Evidence

`tools/out/me.out` shows `scopes=["read"]`; `tools/out/quote.out` shows the 403
on the trade route.

## Environment

bot-api.perp.city, 2026-12-16.
