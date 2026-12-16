# Developer key from POST /auth/keys has read scope only; `trade` cannot be selected

Severity: major
Area: auth / docs

## Steps to reproduce

1. Mint a developer key with `POST /auth/keys` (Privy-authenticated): body is
   `{"name": "hermes"}` — `CreateKeyRequest` has no `scopes` field.
2. `GET /me` with that key: `api_key.scopes = ["read"]`,
   `trading_address = null`.
3. `POST /trade/quote` → 403.

```
$ python3 tools/quote.py ~/.hermes/keys/perp-city-api-key
403 {"error":{"code":"insufficient_scope","message":"This API key lacks the required
scope(s): trade. It has: read. Mint a key with the needed scopes at
https://perp.city/developer."}}
```

## Expected

Either `POST /auth/keys` accepts a scope list, or the `/developer` page where the
error sends you lets you pick `read` + `trade`.

## Actual

`CreateKeyRequest` has only `name`. The error points to `/developer`, where a key
is also minted without a scope picker. The only way to get `trade` that worked is
the device-pairing flow (item 003), which is not mentioned in either place.

## Evidence

`tools/out/me.out`, `tools/out/quote.out`.

## Environment

bot-api.perp.city, OpenAPI 3.1.0, API v2.1.0, 2026-12-16.
