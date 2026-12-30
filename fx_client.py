"""Gateway client for the exchange-rate connector (the Loonie lens).

GiftLedger reads a live USD->CAD rate through a Fly Sprites Custom API
connector (base_api_url https://open.er-api.com).  Every call goes to the
Sprites gateway (``http://sprite.internal/v1/gateway/...``); the Sprite never
holds a credential.  Stdlib only.
"""
from __future__ import annotations

import json
import math
import os
import urllib.error
import urllib.request


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return float(default)


DEFAULT_GATEWAY_ROOT = os.environ.get("GIFT_GATEWAY_ROOT", "http://sprite.internal/v1/gateway").rstrip("/")
DEFAULT_TIMEOUT = _env_float("GIFT_FX_TIMEOUT", 8.0)
DEFAULT_BASE = os.environ.get("GIFT_FX_BASE", "USD")
DEFAULT_QUOTE = os.environ.get("GIFT_FX_QUOTE", "CAD")


class FxNotAvailable(Exception):
    """The exchange-rate connector is not usable from this Sprite."""


class FxError(Exception):
    """The connector answered, but not with a usable rate."""


def _get(url: str, timeout: float, retries: int = 1) -> bytes:
    """GET through the gateway. Retries 5xx/408/429 and network errors only."""
    import time
    last = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
        delay = 0.5
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            body = b""
            try:
                body = e.read()
            except Exception:
                pass
            last = "HTTP %s %s" % (e.code, body[:160].decode("utf-8", "replace"))
            if e.code < 500 and e.code not in (408, 429):
                break
            try:
                ra = e.headers.get("Retry-After") if e.headers else None
                if ra is not None:
                    val = float(ra)
                    if 0 <= val <= 2:
                        delay = val
            except (TypeError, ValueError):
                pass
        except (urllib.error.URLError, OSError) as e:
            last = str(e)
        if attempt >= retries:
            break
        time.sleep(delay)
    raise FxError("exchange-rate call failed: %s" % last)


def discover_fx_base(root: str | None = None) -> str:
    """Find the Custom API connector's gateway base URL from /v1/gateway/list."""
    base = os.environ.get("GIFT_FX_GATEWAY_BASE_URL")
    if base:
        return base.rstrip("/")
    root = (root or DEFAULT_GATEWAY_ROOT).rstrip("/")
    try:
        body = _get(root + "/list", timeout=6, retries=0)
        data = json.loads(body.decode("utf-8", "replace") or "{}")
    except Exception as e:
        raise FxNotAvailable("gateway list unreachable: %s" % e)
    if not isinstance(data, dict):
        raise FxNotAvailable("gateway list answered with an unexpected body")
    cands = [c for c in (data.get("connections") or [])
             if isinstance(c, dict) and str(c.get("provider", "")).lower() == "custom_api"
             and c.get("gateway_base_url")]
    wanted = (os.environ.get("GIFT_FX_CONNECTION_ID") or "").strip()
    if wanted:
        hit = next((c for c in cands if str(c.get("id", "")) == wanted), None)
        if hit is None:
            raise FxNotAvailable("GIFT_FX_CONNECTION_ID %r matched no custom_api connector" % wanted)
        return str(hit["gateway_base_url"]).rstrip("/")

    def _fx(c):
        hay = " ".join(str(c.get(k) or "") for k in
                       ("usage_snippet", "gateway_base_url", "provider_info")).lower()
        return any(t in hay for t in ("er-api", "exchange", "fx"))

    marked = [c for c in cands if _fx(c)]
    if len(marked) == 1 or (not marked and len(cands) == 1):
        return str((marked or cands)[0]["gateway_base_url"]).rstrip("/")
    if not cands:
        raise FxNotAvailable("exchange-rate connector (custom_api) is not connected for this Sprite")
    raise FxNotAvailable("multiple custom_api connectors - set GIFT_FX_GATEWAY_BASE_URL")


def fetch_rate(base: str | None = None, quote: str | None = None,
               base_url: str | None = None, timeout: float | None = None) -> dict:
    """One live rate through the custom_api connector.

    Returns {"base": "USD", "quote": "CAD", "rate": 1.37, "updated": "..."}.
    """
    base = (base or DEFAULT_BASE).upper()
    quote = (quote or DEFAULT_QUOTE).upper()
    base_url = base_url or discover_fx_base()
    timeout = DEFAULT_TIMEOUT if timeout is None else timeout
    body = _get("%s/v6/latest/%s" % (base_url, base), timeout=timeout, retries=1)
    try:
        doc = json.loads(body.decode("utf-8", "replace"))
    except Exception as e:
        raise FxError("exchange-rate answer was not JSON: %s" % e)
    if not isinstance(doc, dict):
        raise FxError("exchange-rate answer was not a JSON object")
    if str(doc.get("result", "")).lower() != "success":
        raise FxError("exchange-rate API said: %s" % (doc.get("error-type") or doc.get("result")))
    got_base = str(doc.get("base_code") or "").upper()
    if got_base and got_base != base:
        raise FxError("asked for a %s rate, got a %s rate" % (base, got_base))
    rates = doc.get("rates")
    if not isinstance(rates, dict):
        raise FxError("no rates in the answer")
    try:
        rate = float(rates.get(quote))
    except (TypeError, ValueError):
        raise FxError("no %s rate in the answer" % quote)
    if not math.isfinite(rate) or rate <= 0:
        raise FxError("bogus %s rate: %r" % (quote, rate))
    return {
        "base": base,
        "quote": quote,
        "rate": rate,
        "updated": str(doc.get("time_last_update_utc") or ""),
    }
