"""Deterministic Elf Wisdom: a wry budget one-liner and next-gift suggestions.

No model, no network: every word comes from the ledger numbers, so the page
never depends on an external service to say something useful.
"""
from __future__ import annotations

import hashlib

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


def _money(x) -> str:
    try:
        return "${:,.2f}".format(float(x))
    except (TypeError, ValueError):
        return "$0.00"


def build(summary: dict) -> dict:
    """Return {"one_liner": str, "suggestions": [{recipient,gift,why}], "source": "rules"}."""
    s = summary or {}
    budget = float(s.get("budget") or 0)
    spent = float(s.get("spent") or 0)
    left = float(s.get("remaining") or 0)
    ideas = [i for i in (s.get("ideas") or []) if isinstance(i, dict)]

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
        key=lambda i: (float(i.get("price") or 0), str(i.get("recipient", "")), str(i.get("gift", ""))),
    )
    suggestions = []
    for i in ordered[:3]:
        who = str(i.get("recipient") or "").strip()
        if not who:
            continue
        gift = str(i.get("gift") or "").strip() or _gift_for(who)
        price = float(i.get("price") or 0)
        if left >= price:
            why = _money(price) + " - fits in what is left"
        else:
            why = _money(price) + " - needs a little budget juggling"
        suggestions.append({"recipient": who, "gift": gift, "why": why})

    if not suggestions and s.get("people"):
        for p in s["people"][:3]:
            who = str(p.get("recipient") or "").strip()
            if who and not p.get("ideas"):
                suggestions.append({
                    "recipient": who,
                    "gift": _gift_for(who),
                    "why": "already sorted? then this is just extra credit",
                })

    return {"one_liner": line, "suggestions": suggestions[:3], "source": "rules"}
