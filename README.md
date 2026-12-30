# GiftLedger

A tacky-sweater holiday gift ledger on a **Fly.io Sprite** — with a live **Loonie lens** (USD → CAD) fed by a **Fly Sprites Custom API connector**.

**Live dashboard:** https://giftledger-casol.sprites.app
**Fly.io Hack-mas 2026 entry** — built Dec 29–30, 2026.

---

## What it does

Edit `gift-list.csv` right in the dashboard, press **Summon the elves**, and:

- see **budget**, **spent**, **left**, a progress bar and per-recipient cards
- read **Elf Wisdom** — a wry budget one-liner plus the next gifts to buy (deterministic rules, no model)
- get the **Loonie lens**: the same totals in Canadian dollars at a live USD→CAD
  rate fetched through a Fly Sprites **Custom API connector**
- download **`gift-ledger.md`** and **`gift-ledger.json`** from `/files/`

The math is deterministic Python (stdlib only). The Sprite holds **zero credentials**:
the exchange-rate call goes through `sprite.internal/v1/gateway/...` and the
gateway attaches auth.

### List format

```csv
# budget: 300
recipient,gift,price,status
Mom,Wool scarf,35,bought
Mom,Tea sampler,18,idea
Dad,Greenhouse book,24,wrapped
Dad,Socks (the good ones),12,bought
Sister,Headphones,79,bought
Sister,Candle,14,idea
Friend,Steam gift card,25,given
Friend,Board game,32,idea
```

- `# budget: 300` sets the budget (default `$100`).
- Statuses: `idea`, `bought`, `wrapped`, `given` (case-insensitive). Everything
  except `idea` counts as spent.
- Prices may include `$` and thousands separators; the header row is optional.
- The server enforces **8 KB max**, **500 rows max**, and at least one priced row
  (or a proper header); the editor live-counts UTF-8 bytes and blocks saving over
  8 KB. First run with no list plants the starter list.

---

## Architecture

```
Browser
  │ HTTPS
  ▼
https://giftledger-casol.sprites.app            ← the Sprite's public URL
  ▼
Sprite "giftledger" (1 vCPU, 1 GiB)
  └─ agent.py :8080 — Python stdlib ThreadingHTTPServer
       ├─ ledger.py      parse CSV → summary → gift-ledger.md / .json
       ├─ fx_client.py   exchange rate via the Custom API connector
       ├─ wisdom.py      deterministic Elf Wisdom
       └─ ui.py          tacky-sweater dashboard (inline CSS/JS, no assets)
  │ HTTP → http://sprite.internal/v1/gateway/custom_api/<connection_id>/v6/latest/USD
  ▼
Fly Sprites gateway  →  Custom API connector "open-er-api"  →  open.er-api.com
```

### Endpoints

| Route | Method | Purpose |
|---|---|---|
| `/` | GET | Tacky-sweater dashboard |
| `/api/status` | GET | JSON: last run, summary, wisdom, fx, list hash, log, history |
| `/api/list` | GET | The current `gift-list.csv` text |
| `/api/list` | POST | Replace the gift list (validated, 8 KB cap) |
| `/api/run` | POST | Run the elf check now (`409` if one is already running) |
| `/files/gift-ledger.md` | GET | The Markdown ledger |
| `/files/gift-ledger.json` | GET | The JSON ledger |
| `/healthz` | GET | `ok` |
| `/favicon.ico` | GET | `204` (no content) |

---

## How GiftLedger uses the Custom API connector

- **Discovery, no hard-coded IDs:** `GET http://sprite.internal/v1/gateway/list`
  → the `provider: "custom_api"` entry → its `gateway_base_url`.
- **The connector:** "open-er-api", base API `https://open.er-api.com`,
  access policy scoped to Sprite names prefixed `giftledger`.
- **One call per run:** `GET {gateway_base_url}/v6/latest/USD` → read
  `rates.CAD` and `time_last_update_utc`.
- **No credentials on the Sprite.** The upstream requires no key; the gateway
  still proxies every call and enforces the connector policy.
- **Failure is graceful:** if the feed is unreachable, the last cached rate is
  kept and labelled "cached" (dashboard: "cached - connector unreachable last
  run"; ledger: "cached rate - the exchange-rate connector was unreachable on
  the last run"); with no cache the CAD lines are omitted and the ledger is
  still written in USD.
- **The Loonie lens:** budget, spent and left are converted at that rate
  (`CA$ = USD × rate`); the ledger records the rate and its date so totals
  can be re-checked.

---

## Security story

- **No credentials on the Sprite** — no API keys, tokens or accounts. The
  exchange-rate call is routed through the Sprites gateway and its connector policy.
- **Nothing secret in the repo** — `.secrets/`, `state.json` and `data/` are
  git-ignored; `git grep` for token prefixes finds nothing.
- **Public by design** — the dashboard is loginless; the only user data is the
  demo gift list itself, editable within 8 KB and validated before saving.
- **Output is escaped** — every name/value is HTML-escaped; ledger files are
  served only by allow-listed filename (`/files/` has no directory listing).

---

## Run it yourself

```powershell
fly sprites create -o personal giftledger --skip-console
foreach ($f in 'agent.py','ledger.py','ui.py','fx_client.py','wisdom.py') {
  fly sprites file push -o personal -s giftledger -p .\$f /home/sprite/giftledger/$f }
fly sprites services register -o personal -s giftledger http --port 8080 `
  --cwd /home/sprite/giftledger --restart always -- python3 -u agent.py
fly sprites config update -o personal -s giftledger --url-auth public
```

Then create a **Custom API** connector (Connectors → Add connector) with base
`https://open.er-api.com`, any placeholder token, and grant the `giftledger`
Sprite access. Open the Sprite URL and press **Summon the elves**.

Env knobs (optional): `GIFT_PORT` (8080), `GIFT_DATA_DIR` (`data` beside the
code), `GIFT_STATE_PATH` (`state.json` beside the code), `GIFT_MAX_LIST_BYTES`
(8192), `GIFT_FX_TIMEOUT` (8.0 s), `GIFT_FX_BASE`/`GIFT_FX_QUOTE` (USD/CAD),
`GIFT_FX_GATEWAY_BASE_URL` (skips `/v1/gateway/list` discovery),
`GIFT_FX_CONNECTION_ID`, `GIFT_GATEWAY_ROOT` (`http://sprite.internal/v1/gateway`).

---

## Local smoke test

```powershell
python smoke_test.py
```

Starts `mock_gateway.py` (a local stand-in for the Sprites gateway + the
exchange-rate connector) and `agent.py` as subprocesses and runs **32 checks**:
dashboard renders, starter list seeded, totals `$175 / $300`, Loonie lens rate
applied, `gift-ledger.md` + `.json` served, list editing saves/echoes, garbage
list rejected 400, oversize rejected 413, FX failure keeps the cached rate,
recovery on the next run, traversal → 404, status counters, missing-gateway
run still OK. No Fly account needed.

---

## How I built it

I'm 18, in Canada, and built GiftLedger over Dec 29–30, 2026 with an AI coding
agent for Fly.io's Hack-mas. One Fly Sprite (1 vCPU, 1 GiB), one Python process,
stdlib only — `http.server`, `urllib`, `json`, `csv`: nothing to install. The
gift list lives on the Sprite and edits from a deliberately tacky sweater
dashboard (Comic Sans, blinking lights, a marquee, snow, an Ugly Sweater Score).
The ledger math is deterministic; a Fly Sprites Custom API connector feeds live
USD→CAD rates to the Loonie lens; a 32-check smoke test against a mock gateway
keeps it honest. My budget still isn't bigger — it's finally honest in two
currencies.

---

## File map

| File | Role |
|---|---|
| `agent.py` | HTTP server, routes, run orchestration, list validation, state |
| `ledger.py` | CSV parsing, budget math, `gift-ledger.md` / `.json` rendering |
| `fx_client.py` | Custom API connector discovery + USD→CAD rate fetch |
| `wisdom.py` | Deterministic Elf Wisdom (one-liner + next-gift picks) |
| `ui.py` | Tacky-sweater dashboard (inline CSS/JS, `prefers-reduced-motion`) |
| `mock_gateway.py` | Local mock of the Sprites gateway + rate connector (tests only) |
| `smoke_test.py` | 32-check end-to-end smoke test |
| `DEMO.md` | 60-second demo script + social posts |
| `SUBMISSION.md` | Pre-filled answers for the Hack-mas submission form |
| `deploy.ps1` | Push the five runtime files to the Sprite and restart the service |
| `LICENSE` | MIT |

---

## License

MIT — see [LICENSE](LICENSE).
