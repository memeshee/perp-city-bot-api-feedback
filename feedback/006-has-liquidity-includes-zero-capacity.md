# `has_liquidity=true` returns markets that cannot be filled in either direction

Severity: normal
Area: API

## Steps to reproduce

1. `GET /markets?has_liquidity=true&limit=100`.
2. Filter `capacity_long == 0 AND capacity_short == 0`.

## Expected

A market advertised as having liquidity has capacity on at least one side.

## Actual

3 of 31 rows have zero capacity on **both** sides:

| ticker | perp_address | capacity_long | capacity_short |
|---|---|---:|---:|
| MAGNETO | 0x8a0b685eff47548ca33dc57dacec2391e3d9eef9 | 0 | 0 |
| CHINA-PC | 0xb4b5b7fdbe9bb6d8d71506745c72baf5de645dba | 0 | 0 |
| IMI | 0x1db64777f923ecde4f4a872485410ba2da969ccb | 0 | 0 |

These also have `symbol` and `name` empty (only `ticker` set), so a UI iterating
on `has_liquidity=true` shows three dead markets with blank labels.

## Evidence

`tools/out/markets.out`.
