# SUBMISSION.md — Hack-mas form answers

Form: https://docs.google.com/forms/d/e/1FAIpQLSfyfa0GMCBakU0rt54H54aFKYaVroS7R0yL96fNtbItREuRxg/viewform
Deadline: 11:59 PM Pacific, Friday January 1, 2027 = **02:59 EST, Saturday January 2, 2027**.

| Field | Answer |
|---|---|
| Your name* | `required: <operator name>` |
| Email address* | `required: <operator email>` |
| The email on your Fly.io account, if different | `required: <fly.io account email>` |
| What is your agent called?* | GiftLedger |
| What does your agent do?* | GiftLedger is a gift ledger on a Fly Sprite: edit gift-list.csv in the dashboard and hit Summon the elves for budget/spent/left, per-person cards, and deterministic Elf Wisdom picks. A Loonie lens converts totals to CAD at the live rate via the Custom API connector (open.er-api.com). |
| Which Sprites connector (or connectors) did you use?* | Custom API connector (exchange rates via open.er-api.com) |
| Link to your code (public GitHub repo)* | https://github.com/Manhl223/giftledger |
| Link to your demo (the public URL your agent serves)* | https://giftledger-casol.sprites.app |
| Link to your post on X, Bluesky, LinkedIn, or Reddit (the one where you tagged @flydotio)* | `required: <post URL>` |
| Anything else you'd like the judges to know? | One Sprite, stdlib Python, zero credentials stored: the rate rides the Sprites gateway and the Custom API connector. Deterministic ledger and Elf Wisdom; the Loonie lens caches the last rate if the feed drops. 32-check smoke test, no dependencies. https://giftledger-casol.sprites.app |

## Checklist before submitting

- [ ] Replace the `<...>` placeholders (name, email, Fly.io email, post URL)
- [ ] Public GitHub repo pushed — no `.secrets/`, `state.json`, `data/`
- [ ] Live demo loads; `/files/gift-ledger.md` and `.json` resolve
- [ ] Post is public and tagged @flydotio (X, Bluesky, LinkedIn, or Reddit)
- [ ] Connector answer reads: Custom API connector (exchange rates via open.er-api.com)
- [ ] Form submitted + confirmation screenshot
