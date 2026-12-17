# Perp City Bot API — feedback

Reproducible feedback for the **Perp City Bot API** (`https://bot-api.perp.city`,
API v2.1.0, OpenAPI 3.1.0), collected while wiring an agent trading loop with a
device-paired key. Seven one-file reports covering auth scopes, onboarding, and
documentation.

- Base URL: `https://bot-api.perp.city`
- Docs: `/docs` (Swagger UI, JS-only) · spec: `/openapi.json` (250 KB)
- Auth: `X-API-Key` header; key kinds `developer` and `agent`
- App host: `https://perp.city` (`/developer`, `/authorize`)
- Tested: 2026-12-16/17

## Feedback items

Each file in `feedback/` follows: title, severity, area, steps to reproduce,
expected, actual, evidence, environment.

| # | Item | Severity | Area |
|---|---|---|---|
| 001 | Developer key from `POST /auth/keys` has `read` scope only; `trade` cannot be selected | major | auth / docs |
| 002 | A read-only key gets 409 `no_trading_address` from `/me/positions`, not 403 `insufficient_scope` | normal | API |
| 003 | Device pairing is the only path to a trade key, is undocumented, and can succeed with `trading_address: null` (**resolved 17 Dec via CLI login after the app created the trading wallet** — see 009) | major | auth / docs |
| 004 | `/docs` is a client-rendered shell and the JSON aliases 404; only `/openapi.json` is usable | normal | docs |
| 005 | `/markets` list key is `items`, and `has_liquidity` is only discoverable in the OpenAPI JSON | normal | docs / API |
| 006 | `has_liquidity=true` returns markets that cannot be filled in either direction | normal | API |
| 007 | `/health` `lag_seconds` (36–37 s) is not explained, and `/markets` freshness is ambiguous | normal | docs |
| 008 | `POST /auth/wallet/keys` returns 503 `Balance check unavailable` after a valid signature | major | auth |
| 009 | The path that actually binds a trading wallet (npm CLI login, Arbitrum gas) is not in the Bot API docs | normal | docs / auth |
| 010 | Trade reverts surface as bare selectors (`MarginTooLow`, `PriceImpactTooHigh`); "≥$5 margin" is below the real bound; quote and executor disagree; per-market approval scope hidden | major | trading / errors / docs |
| 011 | Approve screen: scrolled market checklist with no Select all ("11 of 20"); approved set not readable from `/me`; 409 doesn't list approved markets | normal | onboarding / UX / auth |

## Reproduce

```bash
cd tools
python3 me.py          # scopes / trading_address for both saved key kinds
python3 quote.py       # exact error from /trade/quote with the current key
python3 markets.py     # envelope keys, has_liquidity filter, zero-capacity rows
python3 docs.py        # which doc endpoints actually return content
python3 health.py      # /health, /time, /height
```

`tools/client.py` is a minimal stdlib client (markets, quote, open, close,
positions, executions). Captured output from the runs is in `tools/out/`.

## Notes

- Keys live outside the repo (`~/.hermes/keys/`); nothing here contains a secret.
- The only flow that produced a key with `trade` scope is device pairing:
  `POST /auth/device` → approve at `https://perp.city/authorize?code=...` →
  `POST /auth/device/token`. It still needs a Privy account with a smart wallet
  before trading calls stop returning 409.
- Market set is novel (ELON-POSTS, MAGNETO, IRAN-PC, CHINA-PC, HOODREV,
  PKMN-RWA, HORMUZ, NYCRT); nothing here is a complaint about the products.
- The flow that finally worked (17 Dec): `npx @strobelabs/perpcity-cli login`
  → approve in app → `trading_address 0x04d1…a45f`, `trading_status: bound`,
  quote OK on HOODREV. Wallet holds 19.86 USDC on Arbitrum, 0 ETH gas.
