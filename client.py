"""Minimal Perp City Bot API client (read path verified; trade path needs a
key with scope 'trade' bound to a Privy smart wallet)."""
import json
import os
import urllib.request

BASE = "https://bot-api.perp.city"
KEY_PATH = os.path.expanduser("~/.hermes/keys/perp-city-api-key")


class PerpCityError(RuntimeError):
    def __init__(self, status, body):
        self.status, self.body = status, body
        super().__init__(f"{status}: {body}")


class PerpCity:
    def __init__(self, key=None):
        self.key = key or open(KEY_PATH).read().strip()

    def _call(self, path, body=None, method=None):
        req = urllib.request.Request(
            BASE + path, data=json.dumps(body).encode() if body is not None else None,
            method=method or ("POST" if body is not None else "GET"),
            headers={"X-API-Key": self.key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            raise PerpCityError(e.code, e.read().decode(errors="replace")[:400])

    def me(self): return self._call("/me")
    def markets(self, liquidity=True, limit=100):
        return self._call(f"/markets?has_liquidity={'true' if liquidity else 'false'}&limit={limit}")
    def market(self, addr): return self._call(f"/markets/{addr}")
    def quote(self, addr, is_long, margin, leverage, slippage_pct=1):
        return self._call("/trade/quote", {"perp_address": addr, "is_long": is_long,
                                           "margin": margin, "leverage": leverage,
                                           "slippage_pct": slippage_pct})
    def open(self, addr, is_long, margin, leverage, slippage_pct=1):
        return self._call("/trade/open", {"perp_address": addr, "is_long": is_long,
                                          "margin": margin, "leverage": leverage,
                                          "slippage_pct": slippage_pct})
    def close(self, addr, position_id, slippage_pct=1):
        return self._call("/trade/close", {"perp_address": addr, "position_id": position_id,
                                           "slippage_pct": slippage_pct})
    def positions(self): return self._call("/me/positions")
    def executions(self): return self._call("/trade/executions")
