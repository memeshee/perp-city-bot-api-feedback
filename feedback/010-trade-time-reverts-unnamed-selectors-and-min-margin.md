# Trade-time reverts surface as bare 4-byte selectors (`0x38f5e1a7`, `0xfb30d03a`), and the documented "$5 minimum margin" is below the real bound

Severity: major
Area: trading / errors / docs

## Steps to reproduce

Live trade on Arbitrum One, key bound, `perpcity open`:

```
open --market HOODREV --long --margin 2  --leverage 2   -> 502 execution_failed  UserOperation reverted ... 0x38f5e1a7
open --market HOODREV --long --margin 5  --leverage 2   -> 502 execution_failed  UserOperation reverted ... 0x38f5e1a7
open --market HOODREV --long --margin 10 --leverage 2   -> 502 execution_failed  UserOperation reverted ... 0xfb30d03a
open --market HOODREV --long --margin 10 --leverage 1   -> 200 {"position_id": "37", "status": "succeeded", "tx_hash": "0x32cab9d0..."}
```

## What the errors mean (only discoverable by decoding)

The message has no name, only the selector; `4byte.directory` returns 0 rows
for `0x38f5e1a7`. The names live only inside the SDK bundle
(`@strobelabs/perpcity-sdk`, `ERROR_SELECTORS`):

| Selector | Name | Triggered at |
|---|---|---|
| `0x38f5e1a7` | `MarginTooLow()` | margin 2 and margin 5 |
| `0xfb30d03a` | `PriceImpactTooHigh()` | margin 10 at 2x (notional $20) |

## Issues

1. **The error text never says the error name or the limit that was missed.**
   "UserOperation reverted during simulation with reason: 0x38f5e1a7" costs a
   full SDK dive to translate; it should read `MarginTooLow (min margin $X)`.
2. **The docs say margin "at least $5"** (`docs.perp.city/sdk/open-positions`),
   but margin $5 reverts `MarginTooLow` on HOODREV — the real per-market
   minimum is higher (margin $10 at 1x passes). Either fix the doc or expose
   the per-market `minMargin` in the market payload.
3. **PriceImpactTooHigh at $20 notional on the most liquid market.** HOODREV
   shows `liquidity: 18415208531` and huge OI, but a $20 long at 2x does not
   fit its pool's impact limit. The `/trade/quote` call returned
   `exceeds_liquidity: false` for the same size right before the revert, so the
   quote and the executor disagree on what is acceptable. Bots cannot size
   without an `amt1_limit`-style max size in the quote response.
4. **Per-market approval scope is invisible until you hit it.** A key paired
   via `perpcity login` answers `market_not_approved` ("Revoke this key and pair
   again with this market") for any market not enabled in the approve screen —
   but neither `perpcity whoami`, `/me`, nor the docs list which markets the
   key is approved for. `GET /me` should return `approved_markets`.
5. **The docs describe the API as read-only** (`docs.perp.city/bot-api`: "It
   does not place trades; trades are on-chain transactions sent with an SDK")
   while `/trade/open` exists and the CLI trades through it. The Swagger at
   `bot-api.perp.city/docs` has no prose and `docs.perp.city` speaks of SDKs
   only. Two different stories.

## What worked

- With margin $10, leverage 1x, slippage 2%: succeeded on the first try,
  `position_id 37`, tx `0x32cab9d0f6e4734eedb13ecafe0e34bd073de34f918839da67e16e3a093a84bc`.
- Fees on the open: margin 10 USDC → `margin 9973574` (6dp) i.e. ~$9.97 after
  the 1.11%+ opening cost, fill at 0.16381 vs mark 0.16359.
- `perpcity positions --all` lists the bound wallet's history (including a
  closed id 27 from before this key).

## Environment

bot-api.perp.city, `@strobelabs/perpcity-cli@0.1.1`, trading wallet
`0x04d1c514fcd78ab9c19f3e3850d3d86a0d91a45f` (Arbitrum One), 2026-12-17.

## Addendum (18 Dec 2026) — `PriceImpactTooHigh` also blocks CLOSING a $10 position

Position #37 (HOODREV long, margin ~$9.97, 1x) was due out on the z-revert
signal at 09:17 UTC. `close` then failed with `0xfb30d03a` (`PriceImpactTooHigh`)
**33 times over seven hours** before succeeding at 16:14 UTC (`z -3.03`), with
the book showing no exit until then.

```
09:17 close id 37 -> 502 execution_failed ... 0xfb30d03a
09:22 close id 37 -> 502 execution_failed ... 0xfb30d03a
... (33 attempts, every 5 min)
16:14 close id 37 -> 200 succeeded (id 185)
```

Position #56 (TRUMP-POSTS short) had **20 consecutive failed closes** 14:05–14:20
before success at 14:26.

So a bot can be unable to exit a $10 position it was able to open, for hours.

## Addendum 2 — re-entry without an exit

Because the closes failed while the signal kept firing, the bot re-opened the
same market ~25 times in 4.5 hours on TRUMP-POSTS. Nothing in the API or the
CLI's idempotency handling links a failed close of position N to a new
`open_taker` — the same key opened ids 51→53 while 52/53 were still closing.
A `409` on a second open in the same market while flat vs closing would stop
this pattern; or the API could expose an `open_positions` count per market in
`/me`.
