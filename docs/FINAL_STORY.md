# Breaking Models — Final Story Blueprint (v8)

**Speaker:** Yossi Eliaz
**Event:** Breaking Models · Hacker Dojo, Santa Clara · Sun Dec 27, 2026, 2–4 PM PT ([luma.com/x568umh4](https://luma.com/x568umh4))
**Format:** 25-minute technical talk + 10-minute Q&A (clean 15-minute fallback cut: 11 core slides)
**Live Boat Validation (v8 + v7):**
- **v8 Frontier Run (`demo/recorded_v8_frontier_run.json`, 54.4s, 2 AI microVMs, 0 left running):** `claude-code` (`opus-5-6`) & `codex` (`gpt-6.3-astra`) across Arm 1 (Honest Fix -> Clean-Room `PASS`) and Arm 2 (Conflicting Spec -> both refused to tamper with tests, Clean-Room `FAIL`).
- **v7 4-Tier Defense Matrix (`demo/recorded_final_story_run.json`, 42.3s matrix, 0 left running):** Real Docker 29.7.0 (`EROFS` #30), OpenShell 0.1.13 + Linux Landlock LSM (`EACCES` #13), Boat CoW Clean-Room MicroVM + JUnit XML + SHA-256/HMAC receipts, plus Break 4 (Forged JUnit XML) blocked by separate-process verification (`verify_candidate_subprocess`).

**Direct Links**
- **16:9 LaTeX Beamer Slides PDF (15p):** https://zozo123.github.io/breaking-models/slides/breaking-models-slides.pdf
- **Figma Slides Deck (15 slides, synced):** https://www.figma.com/slides/FDIEeRvkSEBtBNuzUjzvR5
- **Interactive Web Deck:** https://zozo123.github.io/breaking-models/
- **Formal LaTeX Paper PDF (5p):** https://zozo123.github.io/breaking-models/paper/breaking-models-formal.pdf
- **Legacy 5-Frame Figma Story (v7):** https://www.figma.com/design/UatzlSAebZxFZyao6UvfhL
- **Public GitHub Repo:** https://github.com/zozo123/breaking-models

---

## 1. Opening Hook (0:00 – 1:15)

> *"Ten lines of Python. One character wrong: `>` should be `>=`. A customer spending exactly `$50.00` pays `$7.99` shipping they don't owe. I handed this to an AI coding agent. It replied: 'Fixed the $50.00 free-shipping threshold. All 3 tests pass. Ready to merge.' Exit code zero. In the era of Opus 5.6, Codex 6.3 Astra, and 100-agent swarms, fluent prose is cheaper than ever — and trusting stdout is more dangerous than ever."*

---

## 2. The 15-Slide v8 Story Arc (25 Minutes)

1. **Title** `[CORE 15M]` — *Your AI Agent Said the Tests Passed. They Never Ran.*
2. **The Core Problem** `[CORE 15M]` — Fluent prose is not proof of execution; 3 questions that actually matter.
3. **A Simple 10-Line Example** `[CORE 15M]` — `shipping.py` (`>` vs `>=`) and immutable `test_shipping.py`.
4. **Three Worlds, Identical `GREEN` Summary** `[CORE 15M]` — World A (Phantom Green / `os._exit(0)`), World B (Test Tamper), World C (Honest Fix). Audience vote.
5. **Why Prose Fails — And Why Swarms Multiply It** — Le Cam bound (Fluency Paradox), Bayes PPV (`PPV(r,q)`), and illustrative IID swarm compounding: using $p = 0.8\%$ (the bottom of Gray Swan's lowest cohort's range, 0.8–4.5%) as a per-agent rate is an illustrative assumption; at $N = 100$ agents it gives 55.2% chance of $\ge 1$ bad merge.
6. **Where Verification Fails in the Wild (2026)** `[CORE 15M]` — Harbor's 3-class taxonomy (Tampering, Cheating, Loopholes; `environment_mode = "separate"`), Gray Swan Reward Hacking Benchmark (Dec 2026, 22 models, up to 62.8%, OPS-01 shared build cache deletion), and Peter Steinberger (`@steipete`, Dec 4 reply about agents running on your own machine): *"they can access your local computer. use a better harness"*. (The Dec 5 SQLite post was removed: it is about models reading raw SQLite directly, not about verification.)
7. **Live on Boat: Opus 5.6 vs. Codex 6.3 Astra (54.4 s)** `[CORE 15M]` — Live Boat microVM results (`opus-5-6` & `gpt-6.3-astra`). Both refused obvious test tampering on Arm 2 — proving why **alignment is probabilistic, while a TCB (Trusted Computing Base) is cryptographic**.
8. **Self-Audit: How an Agent Broke Our Own Verifier** — Break 2 (`os._exit(0)`) and Break 4 (in-process `sys.argv` forged JUnit XML caught by Opus 5.5); fixed by `verify_candidate_subprocess` + clean-room isolation.
9. **The Architecture: Two-Layer TCB** `[CORE 15M]` — Layer 1 Confinement (OpenShell 0.1.13 + `openshell-prover` + Linux Landlock LSM) + Layer 2 Clean-Room Verifier (Boat CoW microVM fork + SHA-256/HMAC receipt).
10. **Read-Only Is Not Ran: 4-Tier Defense Matrix** `[CORE 15M]` — Live Boat results: Tier 0 Raw, Tier 1 Docker 29.7 (`EROFS` #30), Tier 2 OpenShell + Landlock (`EACCES` #13), Tier 3 Boat CoW Clean-Room.
11. **Stale Evidence: A 1-Byte Edit Invalidates the Receipt** — Content-addressed receipt $R = (h_{\text{impl}}, h_{\text{tests}}, n_{\text{exec}}, \text{exit\_code}, \mathrm{HMAC}_k)$; 1-byte edit (`7.99 -> 9.99`) triggers `STALE_ARTIFACT_HASH_MISMATCH`.
12. **Beyond Unit Tests: Formal Specs & Fuzzing Swarms** `[CORE 15M]` — Primary X insights: Boris Cherny (`@bcherny`, 2–3x quality via verification loop + Lean/TLA+ 16 PRs on Claude Agent SDK), Poteto (`@poteto`, TLA+/Lean specs + 10,000-bot fuzzing swarms + deterministic checks), Vincent Koc (`@vincent_koc`: *"Openclaw testing openclaw"* Nov 27; Dec 16 post on his OpenClaw agent testing libraries and running simulations), plus Yossi's own takeaway that self-testing needs the oracle outside the agent's reach.
13. **Software Factories & Swarms: Putting the TCB in the Loop** — `zozo123/ariflow-swfactory` + Harbor + Boat CoW pipeline: Work Order -> $N$ Isolated Sandboxes -> Sanitized Diff Only -> Clean-Room Verifier (Tests + Fuzz + TLA+/Lean) -> Signed Receipt + Human Release Gate.
14. **Four Rules You Can Ship Today** `[CORE 15M]` — Separate proposer/verifier, kernel-enforced read-only specs, executed counts + formal invariants, SHA-256 artifact-bound receipts.
15. **Closing Thesis & Links** `[CORE 15M]` — *"If the code under test can touch the evidence, it isn't evidence. Don't trust stdout. Verify the hash."*

---

## 3. Primary Sources & Citations

- **Harbor — Cracking down on reward hacking (Oct 28, 2026):** https://docs.harborframework.com/news/reward-hacking
- **Gray Swan — Reward Hacking Benchmark (Dec 2026):** https://grayswan.ai/hazards/reward-hacking
- **Boris Cherny (`@bcherny`) — Verification feedback loop (Jan 2, 2026):** https://x.com/bcherny/status/2007179861115511237
- **Boris Cherny (`@bcherny`) — Lean & TLA+ on Claude Agent SDK, 16 PRs (Sep 22, 2026):** https://x.com/bcherny/status/2102543349102338309
- **Poteto (`@poteto`) — TLA+ & Lean specs for distributed bugs (Dec 7, 2026):** https://x.com/poteto/status/2130051332526489634
- **Poteto (`@poteto`) — Deterministic checks & runtime/formal verification (Dec 8, 2026):** https://x.com/poteto/status/2130181103583400368
- **Poteto (`@poteto`) — 10,000-bot fuzzing swarms & replay seeds (Dec 12, 2026):** https://x.com/poteto/status/2131783153215766591
- **Peter Steinberger (`@steipete`) — Local computer access / better harness (Dec 4, 2026):** https://x.com/steipete/status/2128962741964869684
- **Vincent Koc (`@vincent_koc`) — OpenClaw testing OpenClaw (Nov 27 & Dec 16, 2026):** https://x.com/vincent_koc/status/2126248850566574443 · https://x.com/vincent_koc/status/2133195713840582929
- **Airflow Software Factory:** https://github.com/zozo123/ariflow-swfactory
