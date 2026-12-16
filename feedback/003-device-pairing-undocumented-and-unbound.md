# Device pairing is the only path to a trade key, is undocumented, and can succeed with `trading_address: null`

Severity: major
Area: auth / docs

## Steps to reproduce

1. `POST /auth/device {"client_name":"atlas-perp"}` → `user_code`, `device_code`,
   `verification_uri: https://perp.city/authorize?code=...`, `expires_in: 600`.
2. Owner opens the link and approves.
3. `POST /auth/device/token {"device_code": ...}` → `api_key` object with
   `scopes: ["read","trade"]`, `kind: "agent"`, **`trading_address: null`**.
4. `POST /trade/quote` → 409 `no_trading_address`:
   *"This API key is not bound to a trading account with a delegated signer.
   Connect it from the app (/authorize) with an account that has a smart wallet."*

## Expected

- The pairing flow and its polling endpoint appear in the docs prose / quickstart
  (they only exist in `/openapi.json` → `auth` tag).
- If the approving Privy account has no smart wallet, the pairing should say so up
  front instead of minting a key that reports `trade` scope but cannot trade.
- `/me` should expose a field like `tradable: false` with a reason; right now
  `scopes: ["read","trade"]` reads as success.

## Actual

Pairing succeeds, `/me` shows trade scope, and every trading call fails with
`no_trading_address`. The only hint is inside the 409 text.

## Evidence

`tools/out/me.out` (second line: `kind=agent scopes=['read','trade']
trading_address=None`), `tools/out/quote.out`.

## Environment

bot-api.perp.city, 2026-12-16, Privy account without a smart wallet.
