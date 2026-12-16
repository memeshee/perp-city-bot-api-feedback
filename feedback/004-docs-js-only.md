# /docs is a client-rendered shell and the JSON aliases 404; only /openapi.json is usable

Severity: normal
Area: docs

## Steps to reproduce

```bash
for p in /docs /docs/json /docs-json /api/docs /openapi.json /developer; do
  curl -s -o /dev/null -w "$p %{http_code} %{content_type} %{size_download}\n" https://bot-api.perp.city$p
done
```

## Expected

At least one of `/docs/json` or `/docs-json` returns the spec (FastAPI default),
or `/docs` returns server-rendered content.

## Actual

```
/docs            200 text/html 690 bytes          (Swagger UI shell, JS-rendered)
/docs/json       404
/docs-json       404
/api/docs        404
/openapi.json    200 application/json 250467 bytes
/developer       404 on the API host
```

A plain fetch of `/docs` returns 690 bytes of HTML with no operation text, so any
non-JS client (agent, curl, text scraper) sees an empty document. A headless
browser fetch of `https://perp.city/developer` returned **CloudFront 403** while
`curl` with a desktop UA returned 200 — automated onboarding is flaky against the
app host.

## Suggestion

Add `/docs/json` as an alias and an `llms.txt` pointing at `/openapi.json`.

## Evidence

`tools/out/docs.out`.
