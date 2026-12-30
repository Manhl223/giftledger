#!/usr/bin/env python3
"""GiftLedger local smoke test: mock gateway + agent, end to end over HTTP.

    python smoke_test.py

Starts mock_gateway.py (Sprites gateway + exchange-rate connector stand-in)
and agent.py as subprocesses on spare ports, drives the real HTTP surface, and
checks the files the agent writes.  Exits 0 on success, 1 on a failed check.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
MOCK_PORT = 18765
AGENT_PORT = 18080
AGENT2_PORT = 18081


def free_ports(n):
    """Reserve n free localhost TCP ports so parallel test runs cannot collide."""
    socks, ports = [], []
    for _ in range(n):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        socks.append(s)
        ports.append(s.getsockname()[1])
    for s in socks:
        s.close()
    return ports

_checks = 0
_fails = 0


def check(name, cond, detail=""):
    global _checks, _fails
    _checks += 1
    if cond:
        print("PASS  %s" % name)
    else:
        _fails += 1
        print("FAIL  %s  %s" % (name, detail))


def http(method, url, data=None, timeout=40, ctype=None):
    req = urllib.request.Request(url, data=data, method=method)
    if ctype:
        req.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def get_json(url):
    code, body = http("GET", url)
    return code, json.loads(body.decode("utf-8"))


def post_json(url):
    code, body = http("POST", url, data=b"")
    return code, json.loads(body.decode("utf-8"))


def wait_up(url, attempts=60, delay=0.25):
    for _ in range(attempts):
        try:
            code, _ = http("GET", url, timeout=3)
            if code == 200:
                return True
        except Exception:
            pass
        time.sleep(delay)
    return False


CUSTOM = ("# budget: 50\n"
          "recipient,gift,price,status\n"
          "Alex,Book,10,bought\n"
          "Sam,Tea,5,idea\n")


def main():
    global MOCK_PORT, AGENT_PORT, AGENT2_PORT
    MOCK_PORT, AGENT_PORT, AGENT2_PORT = free_ports(3)
    tmp = tempfile.mkdtemp(prefix="giftledger-smoke-")
    procs = []
    try:
        env = dict(os.environ)
        env["GIFT_GATEWAY_ROOT"] = "http://127.0.0.1:%d/v1/gateway" % MOCK_PORT
        env["GIFT_STATE_PATH"] = os.path.join(tmp, "state.json")
        env["GIFT_DATA_DIR"] = os.path.join(tmp, "data")
        env["GIFT_PORT"] = str(AGENT_PORT)

        procs.append(subprocess.Popen([PY, os.path.join(HERE, "mock_gateway.py"),
                                       "--port", str(MOCK_PORT)],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        check("mock gateway up", wait_up("http://127.0.0.1:%d/_ctl/ping" % MOCK_PORT))

        procs.append(subprocess.Popen([PY, "-u", os.path.join(HERE, "agent.py")],
                                      cwd=HERE, env=env,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        base = "http://127.0.0.1:%d" % AGENT_PORT
        mock = "http://127.0.0.1:%d" % MOCK_PORT
        check("agent healthz", wait_up(base + "/healthz"))

        code, body = http("GET", base + "/")
        html = body.decode("utf-8", "replace")
        check("dashboard 200 + title", code == 200 and "GIFT LEDGER" in html, "code=%s" % code)
        check("dashboard has editor + summon button",
              'id="listtext"' in html and "Summon the elves" in html)

        code, st = get_json(base + "/api/status")
        check("status before runs", code == 200 and st["runs"] == 0 and st["ok"] is None, str(st)[:200])

        code, body = http("GET", base + "/api/list")
        check("GET /api/list serves starter list",
              code == 200 and b"recipient,gift,price,status" in body, "code=%s" % code)

        # --- run 1: seeds the list file, tallies, FX via connector, writes ledger files
        code, res = post_json(base + "/api/run")
        s = res.get("summary") or {}
        check("run 1 ok + seeded", code == 200 and res.get("ok") is True and res.get("seeded") is True,
              str(res)[:300])
        check("run 1 spent=175 budget=300 ideas=3",
              s.get("spent") == 175.0 and s.get("budget") == 300.0 and len(s.get("ideas") or []) == 3,
              str(s)[:300])
        w = res.get("wisdom") or {}
        check("run 1 has Elf Wisdom", bool(w.get("one_liner")) and w.get("source") == "rules", str(w)[:200])
        fx = res.get("fx") or {}
        check("run 1 Loonie lens ok rate=1.3721",
              fx.get("ok") is True and abs(float(fx.get("rate") or 0) - 1.3721) < 1e-6
              and fx.get("quote") == "CAD", str(fx)[:200])

        code, md = http("GET", base + "/files/gift-ledger.md")
        md_text = md.decode("utf-8", "replace")
        check("gift-ledger.md served", code == 200 and "Spent: $175.00" in md_text, "code=%s" % code)
        check("md has Loonie lens + Elf Wisdom",
              "## Loonie lens" in md_text and "1 USD = 1.3721 CAD" in md_text and "## Elf Wisdom" in md_text)
        check("md has per-recipient table", "| Recipient |" in md_text and "| Mom |" in md_text)

        code, js = http("GET", base + "/files/gift-ledger.json")
        doc = json.loads(js.decode("utf-8"))
        check("gift-ledger.json served + parses",
              code == 200 and doc.get("spent") == 175.0 and doc["fx"]["rate"] == 1.3721
              and len(doc.get("ideas") or []) == 3 and "wisdom" in doc, str(doc)[:200])

        # --- edit the list via POST /api/list, then run again
        code, body = http("POST", base + "/api/list", data=CUSTOM.encode("utf-8"),
                          ctype="text/plain; charset=utf-8")
        r = json.loads(body.decode("utf-8"))
        check("POST /api/list saves", code == 200 and r.get("ok") is True and r.get("rows") == 2,
              str(r)[:200])
        code, body = http("GET", base + "/api/list")
        check("GET /api/list echoes the saved text", body.decode("utf-8").strip() == CUSTOM.strip())

        code, res2 = post_json(base + "/api/run")
        s2 = res2.get("summary") or {}
        check("run 2 reflects edited list",
              res2.get("ok") is True and res2.get("seeded") is False
              and s2.get("spent") == 10.0 and s2.get("budget") == 50.0 and s2.get("item_count") == 2,
              str(s2)[:300])

        # --- bad edits are rejected and do not clobber the saved list
        code, body = http("POST", base + "/api/list", data=b"hello world\nnot,a,list",
                          ctype="text/plain")
        r = json.loads(body.decode("utf-8"))
        check("garbage list rejected 400", code == 400 and r.get("ok") is False, str(r)[:200])
        code, body = http("GET", base + "/api/list")
        check("rejected edit left list unchanged", b"Alex,Book,10,bought" in body)

        code, body = http("POST", base + "/api/list", data=b"x" * 9000, ctype="text/plain")
        check("oversize list rejected 413", code == 413, "code=%s" % code)

        # --- connector failure: cached rate, ledger still written
        http("POST", mock + "/_ctl/fx?mode=fail", data=b"")
        code, res3 = post_json(base + "/api/run")
        fx3 = res3.get("fx") or {}
        check("FX failure keeps run ok", res3.get("ok") is True, str(res3)[:200])
        check("FX failure falls back to cached rate",
              fx3.get("ok") is False and abs(float(fx3.get("rate") or 0) - 1.3721) < 1e-6, str(fx3)[:200])
        code, md = http("GET", base + "/files/gift-ledger.md")
        check("md marks the cached rate", b"cached rate" in md)

        http("POST", mock + "/_ctl/fx?mode=ok", data=b"")
        code, res4 = post_json(base + "/api/run")
        check("FX recovers on next run", res4.get("ok") is True and (res4.get("fx") or {}).get("ok") is True,
              str(res4)[:200])

        # --- files: only the two ledger files, nothing else
        code, _ = http("GET", base + "/files/state.json")
        check("traversal / unknown file -> 404", code == 404, "code=%s" % code)
        code, _ = http("GET", base + "/files/../state.json")
        check("dotdot path -> 404", code == 404, "code=%s" % code)

        # --- status after everything
        code, st = get_json(base + "/api/status")
        check("status runs=4 ok=True", st.get("runs") == 4 and st.get("ok") is True, str(st)[:300])
        check("status exposes wisdom + fx + list_hash",
              bool(st.get("wisdom")) and bool(st.get("fx")) and bool(st.get("list_hash")))

        code, body = http("GET", base + "/")
        html = body.decode("utf-8", "replace")
        check("dashboard shows Elf Wisdom + Loonie lens after runs",
              "Elf Wisdom" in html and "Loonie lens" in html and "gift-ledger.md" in html)

        # --- gateway unreachable: clean connector-missing message, page still renders
        env2 = dict(os.environ)
        env2["GIFT_GATEWAY_ROOT"] = "http://127.0.0.1:1/v1/gateway"
        env2["GIFT_STATE_PATH"] = os.path.join(tmp, "state2.json")
        env2["GIFT_DATA_DIR"] = os.path.join(tmp, "data2")
        env2["GIFT_PORT"] = str(AGENT2_PORT)
        procs.append(subprocess.Popen([PY, "-u", os.path.join(HERE, "agent.py")],
                                      cwd=HERE, env=env2,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        base2 = "http://127.0.0.1:%d" % AGENT2_PORT
        check("agent2 healthz", wait_up(base2 + "/healthz"))
        code, res5 = post_json(base2 + "/api/run")
        check("no gateway: run ok, FX marked failed",
              res5.get("ok") is True and (res5.get("fx") or {}).get("ok") is False
              and (res5.get("fx") or {}).get("rate") is None, str(res5)[:200])
        code, page2 = http("GET", base2 + "/")
        check("dashboard renders without the connector", code == 200)

        print("\n%d checks, %d failed" % (_checks, _fails))
        return 0 if _fails == 0 else 1
    finally:
        for p in procs:
            try:
                p.terminate()
            except Exception:
                pass
        time.sleep(0.4)
        for p in procs:
            try:
                p.kill()
            except Exception:
                pass
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
