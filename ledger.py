"""GiftLedger core: parse a gift list, do the holiday math, render the ledger.

Pure stdlib and no I/O: the input is the CSV text and the output is plain
dicts plus the two ledger files the agent writes on the Sprite
(``gift-ledger.md`` and ``gift-ledger.json``).
"""
from __future__ import annotations

import csv
import html
import io
import json
import math
import re
from collections import OrderedDict

STATUSES = ("idea", "bought", "wrapped", "given")
DONE = ("bought", "wrapped", "given")
DEFAULT_BUDGET = 100.0

# Starter list planted on the Sprite the first time the agent runs with no list.
SAMPLE_CSV = """# budget: 300
recipient,gift,price,status
Mom,Wool scarf,35,bought
Mom,Tea sampler,18,idea
Dad,Greenhouse book,24,wrapped
Dad,Socks (the good ones),12,bought
Sister,Headphones,79,bought
Sister,Candle,14,idea
Friend,Steam gift card,25,given
Friend,Board game,32,idea
"""

_STATUS_ALIASES = {
    "idea": "idea", "ideas": "idea", "wish": "idea", "wishlist": "idea",
    "to buy": "idea", "planned": "idea", "want": "idea", "thinking": "idea",
    "bought": "bought", "buy": "bought", "purchased": "bought", "ordered": "bought",
    "wrapped": "wrapped", "wrap": "wrapped",
    "given": "given", "give": "given", "sent": "given", "delivered": "given",
}

_LIST_NAMES = ("recipient", "who", "name", "person", "for")


def _clean_price(text) -> float:
    """'$1,234.50' -> 1234.5 ; junk -> best-effort number or 0.0."""
    s = str(text or "").strip().replace("$", "").replace(",", "").strip()
    if not s:
        return 0.0
    try:
        return round(float(s), 2)
    except ValueError:
        m = re.search(r"-?\d+(?:\.\d+)?", s)
        return round(float(m.group(0)), 2) if m else 0.0


def _clean_status(text) -> str:
    return _STATUS_ALIASES.get((text or "").strip().lower(), "idea")


def parse_gift_list(text: str):
    """Parse gift-list.csv text.

    Returns (rows, budget, warnings).  A line ``# budget: 300`` sets the
    budget.  A header row is optional.  Columns: recipient, gift, price,
    status.  Unknown statuses become 'idea' with a warning.
    """
    budget = None
    rows = []
    warnings = []
    text = (text or "").lstrip("\ufeff")
    reader = csv.reader(io.StringIO(text))
    for lineno, raw in enumerate(reader, 1):
        if not raw or not any(c.strip() for c in raw):
            continue
        joined = ",".join(raw).strip()
        if joined.startswith("#"):
            m = re.search(r"budget\s*[:=]\s*\$?\s*(-?[\d,]+(?:\.\d+)?)", joined, re.I)
            if m:
                val = round(float(m.group(1).replace(",", "")), 2)
                if not math.isfinite(val):
                    warnings.append("line %d: out-of-range budget ignored" % lineno)
                elif val < 0:
                    warnings.append("line %d: negative budget ignored" % lineno)
                elif budget is None:
                    budget = val
            continue
        low0 = raw[0].strip().lower()
        if not rows and low0 in _LIST_NAMES:
            continue  # header row
        cols = [c.strip() for c in raw] + ["", "", "", ""]
        who, gift, price_s, status_s = cols[0], cols[1], cols[2], cols[3]
        if not who:
            warnings.append("line %d: no recipient, skipped" % lineno)
            continue
        status = _clean_status(status_s)
        if status_s and status_s.strip().lower() not in _STATUS_ALIASES:
            warnings.append("line %d: unknown status %r -> idea" % (lineno, status_s.strip()))
        price = _clean_price(price_s)
        if not math.isfinite(price):
            warnings.append("line %d: non-finite price for %s ignored" % (lineno, gift or who))
            price = 0.0
        if price < 0:
            warnings.append("line %d: negative price for %s ignored" % (lineno, gift or who))
            price = 0.0
        rows.append({
            "recipient": who,
            "gift": gift,
            "price": price,
            "status": status,
        })
    if budget is None:
        budget = DEFAULT_BUDGET
    return rows, float(budget), warnings


def analyze(text: str) -> dict:
    """Turn gift-list CSV text into the summary the dashboard and ledger use."""
    rows, budget, warnings = parse_gift_list(text)
    people = OrderedDict()
    for r in rows:
        p = people.setdefault(r["recipient"], {
            "recipient": r["recipient"], "items": 0, "spent": 0.0,
            "planned": 0.0, "ideas": 0, "done": 0,
        })
        p["items"] += 1
        p["planned"] = round(p["planned"] + r["price"], 2)
        if r["status"] in DONE:
            p["spent"] = round(p["spent"] + r["price"], 2)
            p["done"] += 1
        else:
            p["ideas"] += 1

    spent = round(sum(r["price"] for r in rows if r["status"] in DONE), 2)
    planned = round(sum(r["price"] for r in rows), 2)
    remaining = round(budget - spent, 2)
    if budget <= 0 or not (math.isfinite(budget) and math.isfinite(spent)):
        pct = 0
    else:
        pct = max(0, min(100, int(round(spent / budget * 100))))
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in STATUSES}
    ideas = [
        {"recipient": r["recipient"], "gift": r["gift"], "price": r["price"]}
        for r in rows if r["status"] == "idea"
    ]
    return {
        "budget": budget,
        "spent": spent,
        "planned": planned,
        "remaining": remaining,
        "over_budget": spent > budget,
        "progress_pct": pct,
        "item_count": len(rows),
        "done_count": sum(counts[s] for s in DONE),
        "status_counts": counts,
        "people": list(people.values()),
        "ideas": ideas,
        "warnings": warnings,
    }


def _bar(pct: int, width: int = 20) -> str:
    filled = max(0, min(width, int(round(pct / 100.0 * width))))
    return "[" + "#" * filled + "." * (width - filled) + "]"


def _md(text) -> str:
    """Make a value safe for a markdown table cell / line."""
    s = html.escape(str(text), quote=True)
    return (s.replace("\\", "\\\\").replace("|", "\\|")
            .replace("\r", " ").replace("\n", " ").strip())


def _usd(v) -> str:
    """USD formatting with the sign before the symbol: $12.34 / -$12.34."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        v = 0.0
    return ("-" if v < 0 else "") + "$" + "{:,.2f}".format(abs(v))


def _cad(v) -> str:
    """Canadian-dollar formatting: CA$12.34 / -CA$12.34."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        v = 0.0
    return ("-" if v < 0 else "") + "CA$" + "{:,.2f}".format(abs(v))


def render_markdown(s: dict, when: str, fx: dict | None = None, wisdom: dict | None = None) -> str:
    """The human-readable ledger written to data/gift-ledger.md."""
    out = []
    out.append("# GiftLedger - holiday gift ledger")
    out.append("")
    out.append("_Updated %s_" % when)
    out.append("")
    if s["over_budget"]:
        out.append("**OVER BUDGET by $%.2f - ho ho ho, slow down.**" % (s["spent"] - s["budget"]))
        out.append("")
    out.append("Budget: %s  |  Spent: %s  |  Left: %s  |  Progress: %d%%" % (
        _usd(s["budget"]), _usd(s["spent"]), _usd(s["remaining"]), s["progress_pct"]))
    out.append("")
    out.append("`%s %d%%`" % (_bar(s["progress_pct"]), s["progress_pct"]))
    out.append("")
    out.append("## Per recipient")
    out.append("")
    out.append("| Recipient | Gifts | Done | Spent | Planned |")
    out.append("|---|---:|---:|---:|---:|")
    for p in s["people"]:
        out.append("| %s | %d | %d | $%.2f | $%.2f |" % (
            _md(p["recipient"]), p["items"], p["done"], p["spent"], p["planned"]))
    out.append("")
    out.append("## Still just an idea (%d)" % len(s["ideas"]))
    out.append("")
    if s["ideas"]:
        for i in s["ideas"]:
            out.append("- **%s** - %s ($%.2f)" % (
                _md(i["recipient"]), _md(i["gift"]) or "(no gift named)", i["price"]))
    else:
        out.append("Nothing left on the wish list. The elves are impressed.")
    out.append("")
    if fx and fx.get("rate"):
        out.append("## Loonie lens")
        out.append("")
        out.append("1 %s = %.4f %s (%s)" % (_md(fx.get("base") or "USD"), fx["rate"],
                                             _md(fx.get("quote") or "CAD"),
                                             _md(fx.get("updated") or "rate date unknown")))
        out.append("")
        out.append("- Budget: %s | Spent: %s | Left: %s" % (
            _cad(s["budget"] * fx["rate"]), _cad(s["spent"] * fx["rate"]),
            _cad(s["remaining"] * fx["rate"])))
        if not fx.get("ok", True):
            out.append("- _(cached rate - the exchange-rate connector was unreachable on the last run)_")
        out.append("")
    elif fx:
        out.append("## Loonie lens")
        out.append("")
        out.append("_(exchange rate unavailable - %s)_" % _md(fx.get("error") or "unknown error"))
        out.append("")
    if wisdom:
        out.append("## Elf Wisdom")
        out.append("")
        out.append("_%s_" % _md(wisdom.get("one_liner", "")))
        out.append("")
        for sug in wisdom.get("suggestions") or []:
            out.append("- **%s** - %s (%s)" % (
                _md(sug.get("recipient", "")), _md(sug.get("gift", "")), _md(sug.get("why", ""))))
        out.append("")
    if s["warnings"]:
        out.append("## Elf notes")
        out.append("")
        for w in s["warnings"]:
            out.append("- " + _md(w))
        out.append("")
    out.append("---")
    out.append("")
    out.append("_Generated by GiftLedger on a Fly.io Sprite. Ledger math is deterministic; "
               "the exchange rate arrives through a Sprites Custom API connector._")
    out.append("")
    return "\n".join(out)


def json_safe(v):
    """Deep copy with any non-finite float (NaN, +-inf) replaced by None."""
    if isinstance(v, float):
        return v if math.isfinite(v) else None
    if isinstance(v, dict):
        return {k: json_safe(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [json_safe(x) for x in v]
    return v


def render_json(s: dict, when: str, fx: dict | None = None, wisdom: dict | None = None) -> str:
    """The machine-readable ledger written to data/gift-ledger.json."""
    doc = dict(s)
    doc["generated_at"] = when
    doc["agent"] = "GiftLedger"
    if fx:
        doc["fx"] = fx
    if wisdom:
        doc["wisdom"] = wisdom
    try:
        return json.dumps(doc, indent=2, sort_keys=True, allow_nan=False) + "\n"
    except (ValueError, TypeError):
        return json.dumps(json_safe(doc), indent=2, sort_keys=True, allow_nan=False) + "\n"
