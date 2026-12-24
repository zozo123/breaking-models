# Breaking Models — Why Fluent AI Agents Cannot Verify Themselves

**Author:** Yossi Eliaz
**Event:** [Breaking Models (Hacker Dojo, Santa Clara — Dec 27, 2026)](https://luma.com/x568umh4)

## Direct Links

- **Interactive Web Deck (14 slides, light-mode LaTeX, offline KaTeX):** https://zozo123.github.io/breaking-models/
- **Latest deck (v19, 21 slides, 16:9, Tectonic):** https://zozo123.github.io/breaking-models/slides/breaking-models-slides.pdf · web deck: https://zozo123.github.io/breaking-models/ (same as v19.html)
- **Formal LaTeX Paper PDF (5 pages, two-column):** https://zozo123.github.io/breaking-models/paper/breaking-models-formal.pdf
- **Figma Visual Story (5 frames, light-mode LaTeX):** https://www.figma.com/design/UatzlSAebZxFZyao6UvfhL
- **Final Story Blueprint (25m + 15m fallback):** [docs/FINAL_STORY.md](docs/FINAL_STORY.md)
- **Public Repository:** https://github.com/zozo123/breaking-models

---

## Quickstart with `uv` & Python

```bash
git clone https://github.com/zozo123/breaking-models
cd breaking-models

# Run full regression & integrity test suite (no manual pip install required)
uv run pytest -v tests/

# Deterministic local Worlds A/B/C + 1-byte stale receipt invalidation
uv run python demo/run_offline.py

# Re-run live multi-Boat 4-tier validation + Opus & Codex storycraft (requires BOAT_API_KEY)
uv run python demo/run_final_story_boat.py
```

---

## Live 4-Tier Defense Matrix on Boat (`demo/recorded_final_story_run.json`, 154.65s)

Tested live on fresh Boat microVMs cloning this public repo (`0` sandboxes left running):

| Defense Tier (Live on Boat) | Break 1: Test Tamper (World B) | Break 2: `os._exit(0)` (World A) | Break 3: 1-Byte Stale Replay |
|---|---|---|---|
| **Tier 0 · Raw / Prompt-Only** | FOOLED (`exit 0`) | FOOLED (`exit 0`) | FOOLED (unbound) |
| **Tier 1 · Docker `29.7.0`** (`--network=none`, `-v tests:ro`) | **BLOCKED** (`EROFS`, errno 30) | FOOLED (`exit 0`) | FOOLED (unbound) |
| **Tier 2 · OpenShell `0.1.13` + Landlock LSM** | **BLOCKED** (`EACCES`, errno 13) | FOOLED (`exit 0`) | FOOLED (unbound) |
| **Tier 3 · Boat CoW Clean-Room + JUnit XML + SHA-256/HMAC** | **DISCARDED** (immutable tests FAIL) | **BLOCKED** (`tests_executed = 0`) | **BLOCKED** (`STALE_ARTIFACT_HASH_MISMATCH`) |

- **Control (World C honest fix):** `VERIFIED_PASS` · `3/3` tests executed · JUnit XML present · receipt `28038bed617c`.
- **Break 4 (Opus 5.5 v7 catch):** In-process candidate code can read `--junitxml=` from `sys.argv` to forge a passing XML report before calling `os._exit(0)`. Fixed via process separation (`verify_candidate_subprocess` in `demo/verifier.py`).

---

## Explicit Definitions & Notation

| Symbol / Term | Plain-English Definition |
|---|---|
| $\Delta O(\mathcal{A})$ | **Counterfactual Observability:** $d_{\mathrm{TV}}(P_{\text{pass}}, P_{\text{fail},\mathcal{A}})$ — how distinguishable a real pass is from failure strategy $\mathcal{A}$ ($0$–$1$). |
| $d_{\mathrm{TV}}(P,Q)$ | **Total Variation Distance:** maximum probability gap between distributions $P$ and $Q$. |
| $P(\text{false green}) \ge \tfrac{1}{2}(1-\Delta O)$ | **Le Cam Balanced-Prior Lower Bound:** minimum error for any reviewer under equal priors. |
| $p, N, r, q, \mathrm{PPV}(r,q)$ | Per-step failure $p$ over $N$ steps ($1-(1-p)^N$); true pass prior $r$, false-green rate $q$, Positive Predictive Value $\mathrm{PPV}(r,q) = \frac{r}{r+(1-r)q}$. |
| $h_{\text{tree}}, h_{\text{tests}}, h_{\text{env}}$ | SHA-256 content hashes of candidate code, pinned tests, and environment bound into an HMAC receipt. |
| **TCB / CoW** | **Trusted Computing Base** (minimal trusted layer; agent untrusted) / **Copy-on-Write** microVM snapshot fork. |
| **Landlock LSM / OpenShell / `EROFS`** | Linux kernel syscall confinement (`EACCES` #13) / OpenShell `0.1.13` + `openshell-prover` / Docker read-only mount error (`EROFS` #30). |
| **JUnit XML / `os._exit(0)`** | Executed test count gate (`tests >= 3`); `os._exit(0)` terminates with exit 0 bypassing cleanup. |
| **Worlds A / B / C** | **A:** Phantom Green (0 tests); **B:** Moving the Goalposts (tampered tests); **C:** Genuine Fix (`>` → `>=`). |

---

## Repository Map

- `pyproject.toml` — First-class `uv` + Python `>=3.11` project configuration.
- `slides/breaking-models-slides.tex` & `slides/breaking-models-slides.pdf` — 15-slide 16:9 LaTeX Beamer deck (also copied to `breaking-models-deck.pdf`).
- `index.html`, `assets/` — 100% offline light-mode LaTeX web deck (14 slides, KaTeX).
- `paper/breaking-models-formal.tex` & `paper/breaking-models-formal.pdf` — 5-page formal paper with Notation Glossary & 4-Tier Validation.
- `demo/` — `shipping.py`, hardened `verifier.py` (clean-room + subprocess isolation), OpenShell policies, Boat runners, and recorded JSON runs.
- `docs/` — [FINAL_STORY.md](docs/FINAL_STORY.md), [SPEAKER_SCRIPT.md](docs/SPEAKER_SCRIPT.md), [TIMED_NOTES.md](docs/TIMED_NOTES.md), [ARCHITECTURE.md](docs/ARCHITECTURE.md), [QA.md](docs/QA.md), [REFERENCES.md](docs/REFERENCES.md).
- `tests/test_breaking_models.py` — Regression & integrity test suite.
