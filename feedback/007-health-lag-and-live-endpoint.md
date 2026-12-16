# /health lag_seconds (36–37 s) is not explained, and /markets freshness is ambiguous

Severity: normal
Area: docs

## Steps to reproduce

```
$ curl -s https://bot-api.perp.city/health
{"status":"ok","lag_seconds":36}
$ curl -s https://bot-api.perp.city/height
{"lag_seconds":37,"indexed_at":"...","observed_at":"...","indexed_block":533708858}
```

## Expected

Docs state whether `/markets` mark_price comes from the indexer (lag included) or
from live state, and what a normal lag is.

## Actual

`lag_seconds` is ~36 s and rising (28 s an hour earlier). `/markets/{id}/live`
exists but nothing says it is the fresh path. A bot reading `mark_price` from
`/markets` and comparing it to another venue can be 30+ seconds stale without
knowing.

## Suggestion

Document the lag budget and mark which endpoints are indexed vs live.

## Evidence

`tools/out/health.out`.
