# Perp City Bot API — onboarding & API feedback (v2.1.0)

Tested 2026-12-16 against `https://bot-api.perp.city` with a developer key
minted on perp.city (`pc_bot_…`, 50 chars). Read-only path only — see the
blocker below.

## Blocking: a developer key cannot trade

- `GET /me` returns `api_key.scopes = ["read"]` and `trading_address: null`.
- `POST /trade/quote` → **403 `insufficient_scope`**: *"This API key lacks the
  required scope(s): trade. It has: read. Mint a key with the needed scopes at
  https://perp.city/developer."*
- `GET /me/positions` → **409 `no_trading_address`**: *"This API key is not
  bound to a trading account. Keys minted via Privy for a user with a smart
  wallet are; pass holder= to /positions instead."*

Two different errors for the same cause, and neither the OpenAPI description
nor the /docs page says that a key needs a **trade scope AND a bound Privy
smart wallet** before any trade endpoint works. Suggested:
1. Add `scopes` to the auth docs and to the `POST /auth/keys` description.
2. Make `/me/positions` return 403 `insufficient_scope` when the key only has
   `read`, reserving 409 for a trade key with no wallet.
3. Add a `GET /me` example to the quickstart showing the three fields to check
   (`api_key.scopes`, `trading_address`, `privy_did`).

## Docs are JS-only

- `/docs` (Swagger UI) returns an empty page to any text fetcher.
- `/docs/json`, `/docs-json`, `/api/docs` → 404. Only `/openapi.json` (250 KB)
  works.
- Suggest `/docs/json` as an alias, plus an `llms.txt` / `openapi.md` for agents.
  Agented onboarding dies at step 0 without this.

## Market filter keys are not documented

- `/markets` returns `{offset, total, limit, items}` — the list key is `items`,
  not `markets`/`data`. A client written from the Swagger summary alone gets an
  empty list.
- `has_liquidity` works (69 markets → 31 with liquidity, 38 without), but the
  shape of the filter is only in `/openapi.json`, not in the docs prose.
- 3 returned rows have empty `ticker` and `name` (they still have `symbol`),
  which breaks listing UIs.

## Health / freshness

- `/health` returns `{"status":"ok","lag_seconds":28}` — 28 s of indexer lag.
  Please document whether prices from `/markets` are indexer values or live
  state, and what lag is normal. `/markets/{id}/live` exists but is not
  described as the fresh path.

## What worked well

- `X-API-Key` header, clear JSON error envelope with `code`/`message`/`detail`.
- `POST /trade/open` body is minimal and sane: `perp_address, is_long, margin,
  leverage, slippage_pct (default 1)`; `/trade/quote` takes the same body.
- `POST /trade/close` takes `perp_address, position_id`.
- `/positions/liquidatable`, `/trade/executions`, `/markets/{id}/trades` give
  enough to build a monitor before trading.
- Market set is genuinely novel: ELON-POSTS, MAGNETO, IRAN-PC, CHINA-PC,
  HOODREV, PKMN-RWA, HORMUZ-SHIPS — the "vibe" data products no CEX lists.
