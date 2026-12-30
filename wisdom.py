"""Deterministic Elf Wisdom: a wry budget one-liner and next-gift suggestions.

No model, no network: every word comes from the ledger numbers, so the page
never depends on an external service to say something useful.
"""
from __future__ import annotations

import hashlib
import math

GIFT_IDEAS = (
    "books",
    "cozy socks",
    "a nice candle",
    "a board game",
    "a tea sampler",
    "an herb kit",
)


def _gift_for(name: str) -> str:
    h = hashlib.sha256(str(name).strip().lower().encode("utf-8")).digest()
    return GIFT_IDEAS[int.from_bytes(h[:4], "big") % len(GIFT_IDEAS)]


def _num(x, default=0.0):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return default
    return v if math.isfinite(v) else default


def _money(x) -> str:
    v = _num(x)
    return ("-" if v < 0 else "") + "${:,.2f}".format(abs(v))


def build(summary: dict) -> dict:
    """Return {"one_liner": str, "suggestions": [{recipient,gift,why}], "source": "rules"}."""
    s = summary if isinstance(summary, dict) else {}
    budget = _num(s.get("budget"))
    spent = _num(s.get("spent"))
    left = _num(s.get("remaining"), None)
    if left is None:
        left = budget - spent
    raw_ideas = s.get("ideas")
    ideas = [i for i in (raw_ideas if isinstance(raw_ideas, (list, tuple)) else [])
             if isinstance(i, dict) and str(i.get("recipient") or "").strip()]

    if budget <= 0:
        line = "No budget set - pick the cheapest meaningful gift."
    elif left < 0:
        line = "Over budget by %s. Ho ho hold the sleigh." % _money(-left)
    elif left <= budget * 0.10:
        line = "Only %s left - keep it small and sincere." % _money(left)
    elif not ideas:
        line = "%s still under the tree, and nothing left on the list. The elves salute you." % _money(left)
    else:
        line = "%s still under the tree - room to be thoughtful." % _money(left)

    ordered = sorted(
        ideas,
        key=lambda i: (_num(i.get("price")), str(i.get("recipient") or "").strip(),
                       str(i.get("gift") or "").strip()),
    )
    suggestions = []
    for i in ordered[:3]:
        who = str(i.get("recipient") or "").strip()
        gift = str(i.get("gift") or "").strip() or _gift_for(who)
        price = _num(i.get("price"))
        if left >= price:
            why = "%s - leaves %s of %s" % (_money(price), _money(left - price), _money(left))
        else:
            why = "%s - %s over the %s left" % (_money(price), _money(price - left), _money(left))
        suggestions.append({"recipient": who, "gift": gift, "why": why})

    people = s.get("people")
    if not suggestions and isinstance(people, (list, tuple)):
        for p in people:
            if not isinstance(p, dict):
                continue
            who = str(p.get("recipient") or "").strip()
            if who and not p.get("ideas"):
                suggestions.append({
                    "recipient": who,
                    "gift": _gift_for(who),
                    "why": "No gift idea yet - one to get you started",
                })
                if len(suggestions) >= 3:
                    break

    return {"one_liner": line, "suggestions": suggestions[:3], "source": "rules"}
