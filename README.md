# perp-city-bot-api-feedback

Field notes from integrating the Perp City Bot API (`https://bot-api.perp.city`,
OpenAPI 3.1, v2.1.0) from an agent trading loop.

- `feedback.md` — onboarding and API issues found while wiring a bot key, with
  suggestions (scope/trading-address errors, docs discoverability, market list
  shape, health lag).
- `client.py` — minimal stdlib client: markets, quote, open, close, positions,
  executions. Read path verified against the live API.

Status: read-only key (`scopes: ["read"]`, `trading_address: null`) — trading
endpoints return 403 `insufficient_scope` until a trade-scoped key bound to a
Privy smart wallet is minted at https://perp.city/developer.
