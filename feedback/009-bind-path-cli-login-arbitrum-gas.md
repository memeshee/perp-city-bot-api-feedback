# The path that actually binds a trading wallet: npm CLI login + an Arbitrum wallet with gas (not in the Bot API docs)

Severity: normal (onboarding / docs)
Area: docs / auth

## Steps to reproduce (what worked)

```sh
npx -y @strobelabs/perpcity-cli@0.1.1 login --name atlas-perp-cli
# -> "Approve this device in your browser (same login as the app): https://perp.city/authorize?code=..."
# approve in the app, login process exits and stores ~/.config/perpcity/credentials.json (0600)

perpcity whoami
# -> trading_address 0x04d1c514fcd78ab9c19f3e3850d3d86a0d91a45f, trading_status "bound",
#    api_key kind "agent", scopes ["read","trade"]

perpcity quote --market HOODREV --long --margin 10 --leverage 2
# -> 200 {"fill_price": 0.1640..., "fee_rate": 0.0051, "usd_delta": -20354588, ...}
```

This is the only flow that produced a bound address. Earlier pairings through
`POST /auth/device` + `/authorize` gave keys with `scopes: ["read","trade"]` and
`trading_address: null`, and every trade call answered `409 no_trading_address`
(see item 003).

## What the docs never say

1. **The CLI exists.** `@strobelabs/perpcity-cli` (0.1.1) is the canonical
   login → quote → open → close path and is not linked from `bot-api.perp.city/docs`
   or from the OpenAPI description. An agent that only reads `/openapi.json`
   (the only machine-readable page — item 004) finds `/auth/device` but no working
   path to a bound key.
2. **The account needs a trading wallet first.** Nothing distinguishes "key is
   valid but the account has no trading wallet" from "key lacks scope" until you
   call a trade endpoint. `/me` returns `trading_status` (`null` → `"bound"`) but
   the API docs do not describe the field or its possible values.
3. **Chain is Arbitrum One (42161) and gas is not sponsored.** The only place we
   found the chain was the challenge message itself
   (`"Chain ID: 42161"` in `/auth/wallet/challenge`); the only place gas is
   mentioned is the npm README ("Gas is not sponsored... a wallet that cannot pay
   gets an `insufficient_gas` error"). After binding, the trading wallet had
   **19.86 USDC and 0 ETH on Arbitrum** — quote works, an `open` would need ETH.
   The Bot API docs/OpenAPI state neither the chain nor the gas requirement.
4. **The bound address is not the signer.** The trading wallet
   (`0x04d1...a45f`) differs from the wallet used to sign the wallet-key challenge
   (`0x86e9...636c`, item 008); docs call it "your account's trading wallet" but
   never explain how it is derived or funded.

## Suggestions

- Link the CLI and the testnet host (`https://testnet-bot-api.perp.city`) from
  `/docs` and from the 401/403/409 error text.
- Document `trading_status` on `/me` and list its states.
- Add "chain 42161, needs ETH for gas" next to the trade endpoints — and have
  `GET /me` return the gas requirement or a `fundable` helper.

## Environment

bot-api.perp.city, npm `@strobelabs/perpcity-cli@0.1.1`, 2026-12-17. Bound
trading wallet `0x04d1c514fcd78ab9c19f3e3850d3d86a0d91a45f` (Arbitrum One).
