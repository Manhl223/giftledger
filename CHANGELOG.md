# Changelog

## 2026-12-29 — v2.0.0
Initial v2 release: tacky-sweater gift ledger on a Fly Sprite — ledger, Custom API connector, fx (USD→CAD, cached-rate fallback), deterministic Elf Wisdom, dashboard UI, mock gateway.

## 2026-12-29 — Fix pass
Deep JSON guards (json_safe, allow_nan=False); sign-first USD/CAD formatting; wisdom edge cases; validate_list BOM/CRLF normalisation; UI error handling and live byte counter; fx retry and connector selection.

## 2026-12-29 — Polish pass
Smoke test picks free ports so parallel runs don't collide; README env knobs, favicon row, cached wording, validation split; SUBMISSION repo URL. Smoke test: 32 checks, all passing.
