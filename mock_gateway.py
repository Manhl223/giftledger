#!/usr/bin/env python3
"""Local stand-in for the Fly Sprites gateway + the exchange-rate connector.

Speaks just enough of the real shapes to exercise GiftLedger on a laptop:

    GET  /v1/gateway/list
    GET  /v1/gateway/custom_api/conn_fx/v6/latest/USD
    POST /_ctl/fx?mode=ok|fail     (simulate the connector failing)
    GET  /_ctl/state               (call counters)
    GET  /_ctl/ping
"""
from __future__ import annotations

import argparse
import json
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs

FX_PREFIX = "/v1/gateway/custom_api/conn_fx"
RATES = {"USD": 1.0, "CAD": 1.3721, "EUR": 0.9234, "GBP": 0.79, "JPY": 156.1}


class Store:
    def __init__(self):
        self.lock = threading.Lock()
        self.fx_mode = "ok"
        self.fx_calls = 0
        self.list_calls = 0


def make_handler(store: Store):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "MockSpritesGateway/2.0"

        def log_message(self, fmt, *args):
            pass

        def _send(self, code, body: bytes, ctype="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def _json(self, code, obj):
            self._send(code, json.dumps(obj).encode("utf-8"))

        def _err(self, code, msg, code_name=None):
            self._json(code, {"type": "error", "status": code, "code": code_name or "error", "message": msg})

        def do_GET(self):
            try:
                u = urlsplit(self.path)
                path, q = u.path, parse_qs(u.query)
                if path == "/_ctl/ping":
                    return self._json(200, {"pong": True})
                if path == "/_ctl/state":
                    with store.lock:
                        return self._json(200, {"fx_calls": store.fx_calls,
                                                "list_calls": store.list_calls,
                                                "fx_mode": store.fx_mode})
                if path == "/v1/gateway/list":
                    with store.lock:
                        store.list_calls += 1
                    host = self.headers.get("Host", "127.0.0.1")
                    return self._json(200, {
                        "connections": [{
                            "id": "conn_fx",
                            "provider": "custom_api",
                            "gateway_base_url": "http://%s%s" % (host, FX_PREFIX),
                            "usage_snippet": "curl %s/v6/latest/USD" % FX_PREFIX,
                        }],
                        "restricted": [],
                        "available": [],
                    })
                if path.startswith(FX_PREFIX + "/"):
                    rest = path[len(FX_PREFIX) + 1:]
                    if rest == "v6/latest/USD":
                        with store.lock:
                            store.fx_calls += 1
                            mode = store.fx_mode
                        if mode == "fail":
                            return self._err(503, "exchange-rate upstream unavailable (mock)", "upstream_error")
                        return self._json(200, {
                            "result": "success",
                            "base_code": "USD",
                            "time_last_update_utc": datetime.now(timezone.utc).strftime(
                                "%a, %d %b %Y %H:%M:%S +0000"),
                            "rates": RATES,
                        })
                    return self._err(404, "no mock route " + rest, "not_found")
                return self._err(404, "no route " + path, "not_found")
            except Exception as e:  # noqa: BLE001
                self._err(500, "mock error: %s" % e, "mock_error")

        def do_POST(self):
            try:
                u = urlsplit(self.path)
                path, q = u.path, parse_qs(u.query)
                n = int(self.headers.get("Content-Length") or 0)
                if n:
                    self.rfile.read(n)
                if path == "/_ctl/fx":
                    with store.lock:
                        store.fx_mode = (q.get("mode") or ["ok"])[0]
                        return self._json(200, {"ok": True, "fx_mode": store.fx_mode})
                return self._err(404, "no route " + path, "not_found")
            except Exception as e:  # noqa: BLE001
                self._err(500, "mock error: %s" % e, "mock_error")

    return H


class MockServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    store = Store()
    srv = MockServer(("127.0.0.1", args.port), make_handler(store))
    print("mock gateway on http://127.0.0.1:%d (prefix %s)" % (args.port, FX_PREFIX), flush=True)
    try:
        srv.serve_forever(poll_interval=0.3)
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
