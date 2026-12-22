# Your AI Agent Said the Tests Passed. They Never Ran.

Interactive conference talk, reproducible Python demo, and genuine forkable-sandbox experiment for **Breaking Models** (Hacker Dojo, Santa Clara — Dec 27, 2026).

**Author:** Yossi Eliaz
**Live Interactive Deck:** https://zozo123.github.io/breaking-models/
**Event:** https://luma.com/x568umh4

> **Central question:** *"What did you observe that would have been different if the agent had failed?"*

---

## Provenance Legend (Zero Fabrication)

This repository explicitly distinguishes three execution/data layers:
- **Scripted Proposals** (`demo/candidates.py`): Worlds A (0 tests run), B (test tampering `50.00 -> 50.01`), and C (genuine `>` to `>=` fix) are deterministic scripted candidate behaviors isolating three real failure/success modes.
- **Recorded Boat Run** (`demo/recorded_boat_run.json`): Genuine live execution on 7 isolated compute-only Boat microVMs (base snapshot `bx_jk4b9jyb` + 3 candidate forks + 3 clean verifier forks, 0 AI envs, 55.1s total).
- **Offline Deterministic Run** (`demo/recorded_offline_run.json`): Local reproducible Python run with identical hashes and verdicts, zero API keys required.

---

## Quickstart

### 1. Open the interactive deck (100% offline-capable)
Open `index.html` directly in any browser (no server, no CDN, no build step), or view the deployed GitHub Pages site at https://zozo123.github.io/breaking-models/.

- **Navigate:** `←` / `→` / `Space` (or swipe on mobile)
- **Presenter notes:** `N`
- **15-minute fallback mode:** `F`
- **Audience vote (Slide 4):** `1`, `2`, `3`

### 2. Run the deterministic offline demo
```bash
python3 demo/run_offline.py
```

### 3. Run the live forkable-sandbox demo on Boat
Requires `BOAT_API_KEY` in your environment (uses 0 AI envs and 7/20 compute-only microVMs, auto-cleaned in `finally`):
```bash
BOAT_API_KEY=boat_... python3 demo/run_boat.py
```

### 4. Run automated tests
```bash
pytest -v
```

---

## Repository Contents

| Path | Description |
| --- | --- |
| `index.html`, `assets/` | Self-contained offline-capable interactive presentation |
| `breaking-models-deck.pdf` | Landscape PDF export of the deck |
| `demo/app/` | Broken base `shipping.py` and immutable `test_shipping.py` |
| `demo/candidates.py` | Scripted proposals for Worlds A, B, and C |
| `demo/verifier.py` | Independent clean-snapshot verifier & stale-evidence checker |
| `demo/run_offline.py` | Deterministic offline experiment runner |
| `demo/run_boat.py` | Live Boat (`boat.dev`) forkable microVM runner |
| `demo/recorded_boat_run.json` | Genuine recorded Boat run (real IDs, timings, stdout, SHA-256 receipts) |
| `tests/` | Comprehensive `pytest` test suite |
| `docs/SPEAKER_SCRIPT.md` | Full spoken speaker script |
| `docs/TIMED_NOTES.md` | Minute-by-minute pacing (25m full + 15m fallback) |
| `docs/QA.md` | Technical & beginner Q&A prep |
| `docs/REFERENCES.md` | Verified primary-source citations |
| `docs/ARCHITECTURE.md` | Verification architecture & threat model |
