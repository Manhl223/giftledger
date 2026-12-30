#!/usr/bin/env python3
"""GiftLedger agent - a personal holiday gift ledger on a Fly.io Sprite.

The gift list lives on the Sprite at data/gift-list.csv and is editable from the
dashboard.  Every run:

  1. reads the list and computes budget / spent / left / per-recipient / ideas
     (ledger.py - deterministic Python, no model anywhere near the numbers),
  2. asks the exchange-rate Custom API connector through the Sprites gateway
     for a live USD->CAD rate and shows the totals in loonies (the Loonie lens),
  3. writes data/gift-ledger.md + data/gift-ledger.json (served at /files/...),
  4. builds deterministic "Elf Wisdom": a wry budget line + next-gift picks.

    GET  /                     tacky-sweater dashboard (server-rendered)
    GET  /api/status           JSON state
    GET  /api/list             the current gift-list.csv text
    POST /api/list             replace the gift list (validated, 8 KB cap)
    POST /api/run              run the elf check now
    GET  /files/gift-ledger.md | .json
    GET  /healthz              "ok"

Stdlib only.  No credentials live on the Sprite: the connector call goes to
http://sprite.internal/v1/gateway/... and the Sprites gateway attaches auth.
"""
from __future__ import annotations

import hashlib
import json
import os
import signal
import sys
import threading
import time
import traceback
from collections import deque
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import fx_client
import ledger
import ui
import wisdom

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("GIFT_PORT", "8080"))
DATA_DIR = os.environ.get("GIFT_DATA_DIR") or os.path.join(APP_DIR, "data")
STATE_PATH = os.environ.get("GIFT_STATE_PATH") or os.path.join(APP_DIR, "state.json")
LIST_PATH = os.path.join(DATA_DIR, "gift-list.csv")
LEDGER_MD_PATH = os.path.join(DATA_DIR, "gift-ledger.md")
LEDGER_JSON_PATH = os.path.join(DATA_DIR, "gift-ledger.json")
MAX_LIST_BYTES = int(os.environ.get("GIFT_MAX_LIST_BYTES", "8192"))
MAX_BODY = 1_000_000

SERVED_FILES = {
    "gift-ledger.md": (LEDGER_MD_PATH, "text/markdown; charset=utf-8"),
    "gift-ledger.json": (LEDGER_JSON_PATH, "application/json; charset=utf-8"),
}

STATE_LOCK = threading.Lock()
RUN_LOCK = threading.Lock()

_LOG_TAIL = deque(maxlen=80)
_LOG_LOCK = threading.Lock()


def _tail(n: int) -> list:
    with _LOG_LOCK:
        return list(_LOG_TAIL)[-n:]


# --------------------------------------------------------------------------- #
#  small helpers
# --------------------------------------------------------------------------- #

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso_now() -> str:
    return _utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")


def _stamp(msg: str) -> str:
    return "%s %s" % (_utcnow().strftime("%H:%M:%S"), msg)


def _log(msg: str) -> None:
    line = _stamp(msg)
    with _LOG_LOCK:
        _LOG_TAIL.append(line)
    print(line, flush=True)


def _log_into(st: dict, msg: str) -> None:
    """Log into both the state file's log and the live tail."""
    line = _stamp(msg)
    st.setdefault("log", []).append(line)
    st["log"] = st["log"][-80:]
    with _LOG_LOCK:
        _LOG_TAIL.append(line)
    print(line, flush=True)


def _write_text(path: str, text: str) -> None:
    """Atomic text write (unique tmp + fsync + os.replace)."""
    import uuid
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = "%s.%s.tmp" % (path, uuid.uuid4().hex[:8])
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


# --------------------------------------------------------------------------- #
#  state
# --------------------------------------------------------------------------- #

def blank_state() -> dict:
    return {
        "runs": 0,
        "last_run": None,
        "last_run_human": None,
        "ok": None,
        "error": None,
        "summary": None,
        "wisdom": None,
        "fx": None,
        "list_hash": None,
        "log": [],
        "history": [],
    }


def _coerce_state(st: dict) -> dict:
    """Fill defaults and force the fields the code relies on into shape."""
    base = blank_state()
    if isinstance(st, dict):
        base.update(st)
    try:
        base["runs"] = int(base.get("runs") or 0)
    except (TypeError, ValueError, OverflowError):
        base["runs"] = 0
    if not isinstance(base.get("log"), list):
        base["log"] = []
    if not isinstance(base.get("history"), list):
        base["history"] = []
    return base


def load_state() -> dict:
    with STATE_LOCK:
        try:
            with open(STATE_PATH, "r", encoding="utf-8") as f:
                st = json.load(f)
        except FileNotFoundError:
            return blank_state()
        except Exception as e:
            _log("state unreadable (%s) - starting fresh" % e)
            return blank_state()
    return _coerce_state(st)


def save_state(st: dict) -> None:
    with STATE_LOCK:
        tmp = STATE_PATH + ".%s.tmp" % threading.get_ident()
        try:
            os.makedirs(os.path.dirname(STATE_PATH) or ".", exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(st, f, indent=1, sort_keys=True)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, STATE_PATH)
        except Exception as e:
            _log("could not save state: %s" % e)


# --------------------------------------------------------------------------- #
#  the gift list on disk
# --------------------------------------------------------------------------- #

def _norm_list_text(text: str) -> str:
    """Normalise BOM and line endings for a gift list."""
    return text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")


def _has_csv_header(text: str) -> bool:
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        first = s.split(",")[0].strip().lower()
        return first in ("recipient", "who", "name", "person", "for")
    return False


def validate_list(text: str):
    """Return (ok, message, row_count, budget) for a candidate gift-list.csv."""
    if not isinstance(text, str):
        return False, "list must be text", 0, 0.0
    if not text.strip():
        return False, "the list is empty", 0, 0.0
    if len(text.encode("utf-8", "replace")) > MAX_LIST_BYTES:
        return False, "list too large (max %d bytes)" % MAX_LIST_BYTES, 0, 0.0
    norm = _norm_list_text(text)
    rows, budget, _warnings = ledger.parse_gift_list(norm)
    header = _has_csv_header(norm)
    if len(rows) > 500:
        return False, "too many rows (max 500)", 0, 0.0
    if not rows and not header:
        return False, "no gift rows found - need lines like: recipient,gift,price,status", 0, 0.0
    priced = any(float(r.get("price") or 0) > 0 for r in rows)
    if not priced and not header:
        return False, "no priced gifts found - need lines like: recipient,gift,price,status", 0, 0.0
    return True, "", len(rows), budget


def save_list(text: str, st: dict | None = None):
    """Validate and atomically replace data/gift-list.csv."""
    ok, msg, n, budget = validate_list(text)
    if not ok:
        return False, msg, n, budget
    _write_text(LIST_PATH, _norm_list_text(text))
    return True, "", n, budget


def current_list_text() -> str:
    """The gift-list.csv text on the Sprite (the starter list before the first run)."""
    try:
        return _read_text(LIST_PATH)
    except FileNotFoundError:
        return ledger.SAMPLE_CSV
    except Exception as e:  # noqa: BLE001
        _log("could not read gift-list.csv (%s) - showing the starter list" % e)
        return ledger.SAMPLE_CSV


# --------------------------------------------------------------------------- #
#  the elf check
# --------------------------------------------------------------------------- #

def _fetch_fx(st: dict) -> dict:
    """One exchange-rate read through the custom_api connector; never raises."""
    old = st.get("fx")
    want_base = fx_client.DEFAULT_BASE.upper()
    want_quote = fx_client.DEFAULT_QUOTE.upper()
    try:
        fresh = fx_client.fetch_rate()
        fx = {
            "base": fresh["base"], "quote": fresh["quote"], "rate": fresh["rate"],
            "updated": fresh.get("updated") or "", "fetched_at": _iso_now(), "ok": True,
        }
        _log_into(st, "loonie lens: 1 %s = %.4f %s (%s)" % (
            fx["base"], fx["rate"], fx["quote"], fx["updated"] or "rate date unknown"))
        return fx
    except Exception as e:  # noqa: BLE001 - the rate is a bonus, never fatal
        rate = old.get("rate") if isinstance(old, dict) else None
        if (isinstance(rate, (int, float)) and not isinstance(rate, bool)
                and 0 < rate < float("inf")
                and old.get("quote") == want_quote
                and str(old.get("base") or "").upper() == want_base):
            fx = dict(old)
            fx["ok"] = False
            _log_into(st, "loonie lens unreachable (%s) - keeping the cached rate" % e)
            return fx
        _log_into(st, "loonie lens unavailable: %s" % e)
        return {"ok": False, "error": str(e)[:160],
                "base": fx_client.DEFAULT_BASE, "quote": fx_client.DEFAULT_QUOTE, "rate": None}


def run_once() -> dict:
    """One full pass: read the list -> tally -> FX -> Elf Wisdom -> ledger files."""
    if not RUN_LOCK.acquire(blocking=False):
        return {"ok": False, "busy": True, "error": "an elf check is already running"}
    try:
        return _run_locked()
    finally:
        try:
            RUN_LOCK.release()
        except RuntimeError:
            pass


def _run_locked() -> dict:
    t0 = time.time()
    st = load_state()
    st["runs"] = int(st.get("runs") or 0) + 1
    _log_into(st, "run #%d: elf check started" % st["runs"])

    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        seeded = False
        if not os.path.exists(LIST_PATH):
            _write_text(LIST_PATH, ledger.SAMPLE_CSV)
            seeded = True
            _log_into(st, "no gift-list.csv yet - planted the starter list")

        text = _read_text(LIST_PATH)
        raw = text.encode("utf-8", "replace")
        if len(raw) > MAX_LIST_BYTES:
            text = raw[:MAX_LIST_BYTES].decode("utf-8", "ignore")
            _log_into(st, "gift-list.csv was larger than %d bytes - tallied the first part" % MAX_LIST_BYTES)

        summary = ledger.analyze(text)
        fx = _fetch_fx(st)
        w = wisdom.build(summary)
        when = _utcnow().strftime("%Y-%m-%d %H:%M UTC")
        md = ledger.render_markdown(summary, when, fx=fx, wisdom=w)
        js = ledger.render_json(summary, when, fx=fx, wisdom=w)
        _write_text(LEDGER_MD_PATH, md)
        _write_text(LEDGER_JSON_PATH, js)

        st["summary"] = summary
        st["fx"] = fx
        st["wisdom"] = w
        st["list_hash"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        st["ok"] = True
        st["error"] = None
        _log_into(st, "wrote gift-ledger.md + gift-ledger.json (spent $%.2f of $%.2f, %d%%)"
                  % (summary["spent"], summary["budget"], summary["progress_pct"]))

        result = {
            "ok": True,
            "seeded": seeded,
            "summary": summary,
            "wisdom": w,
            "fx": fx,
            "written": ["/files/gift-ledger.md", "/files/gift-ledger.json"],
            "seconds": round(time.time() - t0, 2),
        }
        return _finish(st, result, t0)

    except Exception as e:  # noqa: BLE001 - the agent must never die on a bad run
        st["ok"] = False
        st["error"] = "%s: %s" % (type(e).__name__, e)
        _log_into(st, "error: %s" % st["error"])
        _log(traceback.format_exc().strip().splitlines()[-1])
        return _finish(st, {"ok": False, "error": st["error"]}, t0)


def _finish(st: dict, result: dict, t0: float) -> dict:
    """Stamp the run into state, save it, hand the result back."""
    now = _utcnow()
    st["last_run"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    st["last_run_human"] = now.strftime("%b %d, %H:%M UTC")
    h = {"ts": st["last_run"], "ok": bool(result.get("ok")),
         "seconds": round(time.time() - t0, 2)}
    s = result.get("summary")
    if s:
        h.update({"spent": s["spent"], "budget": s["budget"], "item_count": s["item_count"]})
    st["history"] = (list(st.get("history") or []) + [h])[-25:]
    save_state(st)
    return result


# --------------------------------------------------------------------------- #
#  page state
# --------------------------------------------------------------------------- #

def page_state() -> dict:
    st = load_state()
    preview = None
    if not st.get("summary"):
        try:
            preview = ledger.analyze(current_list_text() if os.path.exists(LIST_PATH) else ledger.SAMPLE_CSV)
        except Exception:
            preview = None
    return {
        "summary": st.get("summary"),
        "preview": preview,
        "wisdom": st.get("wisdom"),
        "fx": st.get("fx"),
        "runs": st.get("runs", 0),
        "last_run": st.get("last_run_human"),
        "error": st.get("error"),
        "log": st.get("log") or list(_LOG_TAIL)[-30:],
        "list_text": current_list_text(),
        "history": (st.get("history") or [])[-10:],
    }


def status_doc() -> dict:
    st = load_state()
    return {
        "agent": "GiftLedger",
        "ok": st.get("ok"),
        "runs": st.get("runs", 0),
        "last_run": st.get("last_run"),
        "error": st.get("error"),
        "summary": st.get("summary"),
        "wisdom": st.get("wisdom"),
        "fx": st.get("fx"),
        "list_hash": st.get("list_hash"),
        "log": (st.get("log") or [])[-15:],
        "history": (st.get("history") or [])[-10:],
    }


# --------------------------------------------------------------------------- #
#  HTTP
# --------------------------------------------------------------------------- #

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "GiftLedger/2.0"
    timeout = 75

    def log_message(self, fmt, *args):  # quiet the default stderr chatter
        try:
            _log("http " + (fmt % args))
        except Exception:
            pass

    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None) -> None:
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            if code != 204:
                self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self._headers_sent = True
            if body and code != 204:
                self.wfile.write(body)
        except OSError:
            self.close_connection = True

    def _json(self, code: int, obj) -> None:
        try:
            body = json.dumps(obj, allow_nan=False)
        except (ValueError, TypeError):
            body = json.dumps(ledger.json_safe(obj), allow_nan=False)
        self._send(code, body.encode("utf-8"), "application/json; charset=utf-8")

    def _html(self, code: int, text: str) -> None:
        self._send(code, text.encode("utf-8"), "text/html; charset=utf-8")

    def _text(self, code: int, text: str, ctype: str = "text/plain; charset=utf-8") -> None:
        self._send(code, text.encode("utf-8") if isinstance(text, str) else text, ctype)

    def _fail(self, detail: str) -> None:
        """Last-resort 500: only if nothing was sent yet; always closes."""
        if not getattr(self, "_headers_sent", False):
            self._json(500, {"error": "internal", "detail": detail})
        self.close_connection = True

    def do_GET(self):  # noqa: N802 - stdlib naming
        self._headers_sent = False
        try:
            path = urlsplit(self.path).path.rstrip("/") or "/"
            if path == "/":
                self._html(200, ui.render(page_state()))
            elif path == "/api/status":
                self._json(200, status_doc())
            elif path == "/api/list":
                self._text(200, current_list_text(), "text/csv; charset=utf-8")
            elif path == "/healthz":
                self._text(200, "ok")
            elif path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
            elif path.startswith("/files/"):
                name = path[len("/files/"):]
                spec = SERVED_FILES.get(name)
                if not spec:
                    self._json(404, {"error": "not found", "file": name})
                    return
                file_path, ctype = spec
                try:
                    with open(file_path, "rb") as f:
                        body = f.read()
                except FileNotFoundError:
                    self._json(404, {"error": "no ledger file yet - run the elf check first"})
                    return
                self._send(200, body, ctype)
            else:
                self._json(404, {"error": "not found", "path": path})
        except Exception as e:  # noqa: BLE001
            _log("GET handler error: %s" % e)
            self._fail(str(e))

    def do_POST(self):  # noqa: N802
        self._headers_sent = False
        try:
            path = urlsplit(self.path).path.rstrip("/") or "/"
            te = (self.headers.get("Transfer-Encoding") or "").lower()
            if "chunked" in te:
                self.close_connection = True
                self._json(411, {"error": "chunked bodies not supported"})
                return
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                self.close_connection = True
                self._json(400, {"error": "bad Content-Length"})
                return
            if n < 0:
                self.close_connection = True
                self._json(400, {"error": "bad Content-Length"})
                return
            if n > MAX_BODY:
                self.close_connection = True
                self._json(413, {"error": "body too large"})
                return
            body = self.rfile.read(n) if n else b""

            if path == "/api/run":
                res = run_once()
                self._json(409 if res.get("busy") else 200, res)
                return

            if path == "/api/list":
                if n > MAX_LIST_BYTES:
                    self._json(413, {"ok": False, "error": "list too large (max %d bytes)" % MAX_LIST_BYTES})
                    return
                try:
                    text = body.decode("utf-8")
                except UnicodeDecodeError:
                    self._json(400, {"ok": False, "error": "the list must be UTF-8 text"})
                    return
                ok, msg, rows, budget = save_list(text)
                if not ok:
                    self._json(400, {"ok": False, "error": msg})
                    return
                _log("list saved: %d row(s), budget $%.2f" % (rows, budget))
                self._json(200, {"ok": True, "rows": rows, "budget": budget})
                return

            self._json(404, {"error": "not found", "path": path})
        except Exception as e:  # noqa: BLE001
            _log("POST handler error: %s" % e)
            self._fail(str(e))


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 128


def main() -> int:
    _log("GiftLedger starting on 0.0.0.0:%d (data=%s, state=%s)" % (PORT, DATA_DIR, STATE_PATH))
    srv = Server(("0.0.0.0", PORT), Handler)

    def _stop(*_):
        threading.Thread(target=srv.shutdown, daemon=True).start()

    try:
        signal.signal(signal.SIGTERM, _stop)
        signal.signal(signal.SIGINT, _stop)
    except Exception:
        pass

    try:
        srv.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
