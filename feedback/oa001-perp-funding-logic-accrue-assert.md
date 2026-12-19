# OA001 — `PerpFundingLogic.accrue` assert brick on an empty market (unvalidated lead)

**Status:** unvalidated lead, not a confirmed bug. Not a contest submission
(Guardian Defender pays Critical only; this is availability of an already-empty
market).

**Target:** PerpCity Contracts, `src/libraries/PerpFundingLogic.sol` at commit
`83f5c1be01c5480a1c1a7b4b4dac056f0bacab55` (contest snapshot, GuardianOrg repo).
The same file is identical on `StrobeLabs/perpcity-contracts` `main`
(`dcb1ecd2d1`, 16 Dec) — the assert is still present.

## Where

- `src/libraries/PerpFundingLogic.sol:99-102`, inside `accrue()`:

```solidity
int256 exposureX96 = state.baseX96 + state.inventoryX96;
if (state.makerLiquidity == 0) {
    // Capacity rules prohibit nonzero taker OI without makers, so no position holds perps.
    assert(exposureX96 == 0);
    return;
}
```

- Reached from `src/libraries/PerpLogic.sol:388` (`_previewAccrue`) on every
  action that accrues — open/adjust/move/liquidate/backstop, `touch()`.

## Hypothesis

`baseX96` is booked from exact V4 perp atom deltas; `inventoryX96` from the
quantized `Q192 / sqrtP` replay (`inverseSqrtPriceX96`, floored). In exact
arithmetic they cancel when the last maker leaves; with integer rounding each
segment / liquidity add-remove at a moved price can leave dust. If any dust
survives `makerLiquidity == 0`, the `assert` panics and every accruing action
reverts — the (empty) market can never be reopened.

## Evidence — and its limits

- One scratch Foundry run (commit `83f5c1b`) left after a full unwind:
  `exposureX96 = -144,619,137,883,219,237,764,227,676,608` wei ≈ −1.83 perps,
  and the next `touch()` reverted.
- A targeted 2,250-sequence fuzz + 48,000-call invariant campaign did **not**
  reproduce it under realistic liquidity (all `exposureX96 == 0`). Only extreme
  synthetic sizes produced a mismatch, and the last-maker exit there reverted
  `ShortCloseCapacityExceeded` first.
- Test coverage gap: the accrue fuzz bounds `makerLiquidity` to `>= 1`
  (`boundUint128(makerLiquidity, 1, ...)`), so the zero-liquidity branch is
  untested.

## Impact if real

- DoS / permanent unavailability of an **already-empty** market; market cannot
  be reopened. No user funds: capacity forces `oi.long == oi.short == 0` before
  the last maker exits; fee collection/`donate`/`claimSurplus`/withdrawals skip
  accrual.

## Suggested fix

1. Don't `assert` a state integer rounding can violate. Carry residual
   `exposureX96` as dust when the last maker exits and fold it into
   `fundingCorrectionX128` at the next maker open (or a custom error + event at
   minimum so the state is diagnosable).
2. Regression test: 2+ makers → taker round trips → full unwind →
   `baseX96 + inventoryX96 == 0` → `touch()` succeeds.
