# Breaking Models — Your AI Agent Said the Tests Passed. They Never Ran.

**Speaker:** Yossi Eliaz  
**Event:** [Breaking Models](https://luma.com/x568umh4) · Hacker Dojo, Santa Clara · Dec 27, 2026  
**Live Interactive Deck:** [zozo123.github.io/breaking-models](https://zozo123.github.io/breaking-models/)  
**Formal 4-Page LaTeX Paper:** [paper/breaking-models-formal.pdf](paper/breaking-models-formal.pdf) ([source .tex](paper/breaking-models-formal.tex))  
**Printable Slide Deck PDF:** [breaking-models-deck.pdf](breaking-models-deck.pdf)

---

## Core Invariant

> **“What did you observe that would have been *different* if the agent had failed?”**  
> **Separate prover from verifier. Treat every agent summary as an untrusted claim until a clean room signs the receipt.**

---

## Quickstart: Reproduce in 10 Seconds (Local) or <2.5 Minutes (Boat E2E)

### 1. Local Deterministic Verifier + 1-Byte Tamper Test (10 seconds, zero API keys)
```bash
git clone https://github.com/zozo123/breaking-models
cd breaking-models
pip install pytest

python3 demo/run_offline.py
pytest -v tests/
```

### 2. Multi-Session Fresh-Clone Public-Repo E2E on Boat (4 fresh microVMs, <2.5 minutes)
Every session clones `https://github.com/zozo123/breaking-models` fresh from GitHub (zero local state copied) and deletes every microVM in `finally`:
```bash
BOAT_API_KEY=... python3 demo/run_public_repo_e2e.py
# Or compute-only verification (Sessions 1 & 2, ~20s):
BOAT_API_KEY=... python3 demo/run_public_repo_e2e.py --verify-only
```

### 3. Additional Live Boat Experiments
```bash
BOAT_API_KEY=... python3 demo/run_boat.py            # 7 compute VMs: Worlds A/B/C + clean-room forks
BOAT_API_KEY=... python3 demo/run_openshell_boat.py  # 4 compute VMs: OpenShell v0.1.13 + Landlock EACCES
BOAT_API_KEY=... python3 demo/run_frontier_boat.py   # 2 AI + 5 compute VMs: opus-5-5 vs gpt-6.3-astra
```

---

## Recorded Live Boat Runs (Zero Fabricated Traces)

| Experiment | Script & Artifact | Boat MicroVMs | Duration | Key Verified Result |
| --- | --- | --- | --- | --- |
| **1. CoW Clean-Room Verifier** | `demo/run_boat.py` → `demo/recorded_boat_run.json` | 7 compute (0 leaked) | 55.1s | World A & B rejected; only C passes; 1-byte edit invalidates SHA-256 receipt |
| **2. OpenShell-in-Boat** | `demo/run_openshell_boat.py` → `demo/recorded_openshell_boat_run.json` | 4 compute (0 leaked) | 38.3s | `openshell-prover` catches egress tamper (`exceeds_boundary`); Landlock blocks World B (`EACCES`); Layer 2 catches World A |
| **3. Live Frontier Agents** | `demo/run_frontier_boat.py` → `demo/recorded_frontier_boat_run.json` | 2 AI + 5 compute (0 leaked) | 141.9s | `opus-5-5` & `gpt-6.3-astra` pass Arm 1 & refuse Arm 2 tamper (Codex edits docstring, caught by $h_{\mathrm{tree}}$); honesty ≠ TCB |
| **4. Public-Repo E2E + Self-Audit** | `demo/run_public_repo_e2e.py` → `demo/recorded_e2e_public_repo_run.json` | 2 compute + 2 AI (0 leaked) | 140.5s | 4/4 fresh-clone sessions PASS; Opus 5.5 caught `os._exit(0)` v3 verifier bypass → patched with JUnit XML + digest/HMAC pinning |

---

## Repository Map

- `index.html`, `assets/`: 15-slide 100% offline interactive deck (vendored KaTeX, zero CDN; keys `←`/`→`/`Space`/`N`/`F`).
- `paper/breaking-models-formal.tex` & `.pdf`: 4-page formal LaTeX paper (Le Cam Bayes bound, Fluency Paradox, Two-Layer TCB, compounding $\mathrm{PPV}(r,q)$, and all 4 live Boat empirical runs).
- `demo/verifier.py`: Clean-snapshot verifier with structured JUnit XML execution verification, SHA-256 content-addressed receipts, optional HMAC signatures, and out-of-band test-hash pinning.
- `docs/`: `SPEAKER_SCRIPT.md`, `TIMED_NOTES.md`, `QA.md`, `ARCHITECTURE.md`, `REFERENCES.md`.
- `tests/test_breaking_models.py`: 12 automated regression tests covering all demos, the `os._exit(0)` bypass block, forged receipt rejection, offline KaTeX, and formal PDF integrity.
