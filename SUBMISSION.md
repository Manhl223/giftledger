# SUBMISSION.md — Hack-mas form answers

Form: https://docs.google.com/forms/d/e/1FAIpQLSfyfa0GMCBakU0rt54H54aFKYaVroS7R0yL96fNtbItREuRxg/viewform
Deadline: 11:59 PM Pacific, Friday January 1, 2027 = **02:59 EST, Saturday January 2, 2027**.

| Field | Answer |
|---|---|
| Your name* | `required: <operator name>` |
| Email address* | `required: <operator email>` |
| The email on your Fly.io account, if different | `required: <fly.io account email>` |
| What is your agent called?* | GiftLedger |
| What does your agent do?* | GiftLedger keeps a holiday gift ledger on a Fly Sprite: edit gift-list.csv right in the dashboard, hit "Summon the elves", and get budget / spent / left, per-recipient cards, deterministic Elf Wisdom picks, and a "Loonie lens" that converts the totals to CAD at a live USD→CAD rate from a Fly Sprites Custom API connector — plus gift-ledger.md and gift-ledger.json at /files/. |
| Which Sprites connector (or connectors) did you use?* | Custom API connector (exchange rates via open.er-api.com) |
| Link to your code (public GitHub repo)* | https://github.com/Manhl223/giftledger |
| Link to your demo (the public URL your agent serves)* | https://giftledger-casol.sprites.app |
| Link to your post on X, Bluesky, LinkedIn, or Reddit (the one where you tagged @flydotio)* | `required: <post URL>` |
| Anything else you'd like the judges to know? | One Fly Sprite, Python stdlib only, zero credentials on the Sprite: the exchange-rate call goes through the Sprites gateway and the Custom API connector. Ledger math and Elf Wisdom are deterministic; the Loonie lens caches the last rate and keeps working if the feed is down. 32-check local smoke test, no dependencies. |

## Checklist before submitting

- [ ] Replace the `<...>` placeholders (name, email, repo URL, post URL)
- [ ] Public GitHub repo pushed — no `.secrets/`, `state.json`, `data/`
- [ ] Live demo loads; `/files/gift-ledger.md` and `.json` resolve
- [ ] Post is public and tagged @flydotio (X, Bluesky, LinkedIn, or Reddit)
- [ ] Connector answer reads: Custom API connector (exchange rates via open.er-api.com)
- [ ] Form submitted + confirmation screenshot
