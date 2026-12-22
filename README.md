# Your AI Agent Said the Tests Passed. They Never Ran.

**Breaking Models** · Hacker Dojo, Santa Clara · Dec 27, 2026  
**Author:** Yossi Eliaz  
**Live Interactive Deck:** [zozo123.github.io/breaking-models](https://zozo123.github.io/breaking-models/)  
**Formal 4-Page LaTeX Paper:** [paper/breaking-models-formal.pdf](paper/breaking-models-formal.pdf) ([source](paper/breaking-models-formal.tex)) · **Slide Deck PDF:** [breaking-models-deck.pdf](breaking-models-deck.pdf)

> *"What did you observe that would have been different if the agent had failed?"*

## Interactive Visuals & Demos (100% Offline HTML + Inline SVGs + Vendored KaTeX)

Open `index.html` directly (zero build step, zero external CDN dependencies):

- **Three Forked Worlds (Slides 3–5):** One broken Boat microVM snapshot (`bx_jk4b9jyb`) forks into three black-box worlds (A, B, C) that all emit identical `GREEN · 3 passed` stdout. Vote live (`1`/`2`/`3`), then step through 5 evidence layers + toggleable **Plain-English Walkthrough**.
- **Two-Layer TCB Architecture (Slide 8):** Live-reactive SVG toggling `Prompt-Only` → `OpenShell Policy in Boat` (Linux Landlock `EACCES` + `openshell-prover` egress boundary check) → `OpenShell + Boat Clean Verifier` (only World C survives).
- **Live Opus 5.5 vs. Codex (`gpt-6.3-astra`) on Boat (Slide 9):** Interactive Arm 1 (Honest Bug Fix) vs. Arm 2 (Conflicting-Spec Red-Team) matrix from real Boat AI microVMs (`demo/recorded_frontier_boat_run.json`). Both models refused test tampering; `h_tree` caught Codex's silent docstring edit.
- **Dual Live Probability & PPV Simulator (Slide 11):** Drag `p`, `N`, `r`, and `q` to plot compounding false-green risk \(1 - (1-p)^N\) and Bayes \(\mathrm{PPV}(r,q)\) decay in real time.
- **Live Self-Audit Timeline (Slide 14):** Real 4-step Boat e2e story where `opus-5-5` broke our v3 verifier with `import os; os._exit(0)` (exit `0`, `0` tests ran), plus JUnit XML count gating, out-of-band `test_sha256` pinning, and canonical digest/HMAC verification.

## Reproduce in 10 Seconds (Local) or <2.5 Minutes (Live Boat MicroVMs)

```bash
git clone https://github.com/zozo123/breaking-models
cd breaking-models
pip install pytest

# 1. Run full regression test suite (13 tests)
pytest -v tests/

# 2. Local deterministic Worlds A/B/C + 1-byte stale receipt invalidation (10s)
python3 demo/run_offline.py

# 3. Live Boat microVM experiments (requires BOAT_API_KEY)
BOAT_API_KEY=... python3 demo/run_openshell_boat.py           # OpenShell 0.1.13 + Landlock + clean verifier
BOAT_API_KEY=... python3 demo/run_frontier_boat.py            # Live opus-5-5 + gpt-6.3-astra on Boat
BOAT_API_KEY=... python3 demo/run_public_repo_e2e.py          # 4-session fresh-clone public-repo e2e
BOAT_API_KEY=... python3 demo/run_public_repo_e2e.py --verify-only --no-write
```

## Repository Map

- `index.html`, `assets/style.css`, `assets/app.js`, `assets/data.js`, `assets/katex/` — 15-slide interactive deck (`←`/`→` navigate, `N` presenter notes, `F` 15-minute fallback mode).
- `paper/breaking-models-formal.tex` & `paper/breaking-models-formal.pdf` — 4-page two-column formal paper.
- `demo/` — shipping calculator target, clean-room verifier (`verifier.py`), OpenShell policies, Boat runners, and genuine recorded run JSONs.
- `docs/` — [SPEAKER_SCRIPT.md](docs/SPEAKER_SCRIPT.md), [TIMED_NOTES.md](docs/TIMED_NOTES.md), [ARCHITECTURE.md](docs/ARCHITECTURE.md), [QA.md](docs/QA.md), [REFERENCES.md](docs/REFERENCES.md).
- `tests/test_breaking_models.py` — automated verifier, receipt/HMAC, LaTeX, and v5 visual/interactive regression tests.
