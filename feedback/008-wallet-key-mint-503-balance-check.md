# POST /auth/wallet/keys fails with 503 "Balance check unavailable; retry shortly" after a valid signature

Severity: major
Area: auth

## Steps to reproduce

1. `POST /auth/wallet/challenge {"address": "0x86e95581e41946ed84956433a8a9c836bcba636c"}` → 200 with
   `{"message": "bot-api.perp.city wants you to mint a PerpCity Bot API key...", "nonce": "...", "expires_at": "..."}`.
2. Sign `message` with the wallet (EIP-191 `personal_sign`).
3. `POST /auth/wallet/keys {"nonce": ..., "signature": "0x...", "name": "atlas-wallet"}`.

## Expected

A minted `pc_bot_` key, bound to that wallet (`trading_address` set), ready for `/trade/quote`.

## Actual

```
503 {"detail":"Balance check unavailable; retry shortly."}
```

Repeated 11 times over ~8 minutes (fresh challenge + fresh signature each time): always 503.
The wallet holds 0.0036 ETH on mainnet (checked at `eth_getBalance`, block latest), so the
balance is not the issue — the server's balance lookup is failing and the endpoint does not
degrade or say which RPC failed.

## Why it matters

This is the only self-serve way to obtain a key whose `trading_address` is non-null:
- developer keys from `POST /auth/keys` are `scopes:["read"]` (item 001),
- device-paired keys get `scopes:["read","trade"]` but `trading_address: null` (item 003),
- and now the wallet path is down with an unhelpful 503.

So an agent that has the wallet key in hand still cannot reach `/trade/quote`.

## Suggestion

- Return the upstream error (which RPC, which chain) and include a `retry_after`.
- Add the wallet-key path to the docs: it is the only route to a bound trading address and
  the only one that needs an on-chain balance check.

## Evidence

`tools/out/wallet_key_503.out` (11 attempts, 2026-12-16 23:40–23:48 local / 16:40–16:48 UTC).

## Environment

bot-api.perp.city, 2026-12-16. Signer 0x86e95581e41946ed84956433a8a9c836bcba636c.
