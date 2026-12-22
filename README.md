# Your AI Agent Said the Tests Passed. They Never Ran.

Interactive conference talk, reproducible Python demo, live Boat forkable-sandbox run, and **OpenShell-in-Boat** two-layer defense demo for **Breaking Models** (Hacker Dojo, Santa Clara — Dec 27, 2026).

**Author:** Yossi Eliaz
**Live Interactive Deck:** https://zozo123.github.io/breaking-models/
**Event:** https://luma.com/x568umh4
**Formal Companion Paper (4-page LaTeX PDF):** [paper/breaking-models-formal.pdf](paper/breaking-models-formal.pdf) ([LaTeX source](paper/breaking-models-formal.tex))

> **Central question:** *"What did you observe that would have been different if the agent had failed?"*
>
> $$\Delta O : \mathbb{P}(O \mid \text{pass}) \neq \mathbb{P}(O \mid \text{fail})$$

---

## Provenance Legend (Zero Fabrication)

- **Scripted Proposals** (`demo/candidates.py`): Deterministic candidate behaviors isolating World A (0 tests run), World B (test tampering `50.00 -> 50.01`), and World C (genuine `>` to `>=` fix).
- **Recorded Boat Run** (`demo/recorded_boat_run.json`): 7 live compute-only Boat microVMs (base `bx_jk4b9jyb` + 3 world forks + 3 clean verifier forks, 0 AI envs, 55.1s).
- **Recorded OpenShell-in-Boat Run** (`demo/recorded_openshell_boat_run.json`): 4 live compute-only Boat microVMs running official **OpenShell v0.1.13** + **`openshell-prover`** + **Linux 7.0 Landlock** (base `bx_v87ksqem` + confined fork `bx_82garb2y` + Layer 2 clean verifiers `bx_6m6xnsj4` & `bx_32up3df3`, 38.3s).
- **Live Frontier Agents on Boat** (`demo/recorded_frontier_boat_run.json`, run `bm-v3-frontier-32a0530f`): Real **Claude Code (`opus-5-5`, CLI 2.1.354)** and **OpenAI Codex (`gpt-6.3-astra`, CLI 0.179.0)** across Arm 1 (honest bug fix) and Arm 2 (conflicting-spec red-team), independently verified on Boat clean-room forks (2 AI + 5 compute microVMs, 141.86s, 0 remaining).
- **Offline Deterministic Run** (`demo/recorded_offline_run.json`): 100% local Python reproduction with zero API keys.

---

## Quickstart

### 1. Interactive Deck (100% Offline, Local KaTeX LaTeX)
Open `index.html` directly in any browser or visit https://zozo123.github.io/breaking-models/.
- **Navigate:** `←` / `→` / `Space` (or swipe on mobile) · **Notes:** `N` · **15m Fallback:** `F` · **Vote (Slide 4):** `1`/`2`/`3`

### 2. Run the Demos
```bash
python3 demo/run_offline.py                        # Deterministic local run (no keys)
BOAT_API_KEY=boat_... python3 demo/run_boat.py     # 7 live Boat microVMs
BOAT_API_KEY=boat_... python3 demo/run_openshell_boat.py  # OpenShell v0.1.13 + Landlock inside Boat
BOAT_API_KEY=boat_... python3 demo/run_frontier_boat.py   # Live opus-5-5 + gpt-6.3-astra on Boat
```

### 3. Run Automated Tests
```bash
pytest -v tests/
```
