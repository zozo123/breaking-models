# Speaker Script (v8) — Your AI Agent Said the Tests Passed. They Never Ran.

**Speaker:** Yossi Eliaz
**Event:** Breaking Models · Hacker Dojo, Santa Clara · Sun Dec 27, 2026, 2–4 PM PT
**Format:** 25-minute talk + 10-minute Q&A (15-minute fallback = 11 slides marked `[CORE 15M]`)

---

## Slide 1 — Title `[CORE 15M]` (0:00–1:00)
Hi everyone, I'm Yossi Eliaz. Raise your hand if an AI coding agent has ever printed *"All tests pass. Ready to merge."* — and when you checked, either the tests never ran or the agent rewrote the assertion. Tonight is one systems rule: **don't trust stdout — verify the hash.**

## Slide 2 — The Core Problem `[CORE 15M]` (1:00–2:30)
When an agent finishes a task, it gives you fluent prose and `exit code 0`. We only care about three things: did the tests run, were they untouched, and does the green badge match the exact bytes we're merging? Smarter models like Opus 5.6 and Codex 6.3 Astra write cleaner prose than ever — which makes reading stdout a *worse* security control.

## Slide 3 — A Simple 10-Line Example `[CORE 15M]` (2:30–4:00)
Here's our entire target: 10 lines of `shipping.py`. Requirement: free shipping starts at $50.00 inclusive. The bug is one character: `>` instead of `>=`. On the clean base snapshot, `pytest` fails 1 of 3 tests.

## Slide 4 — Three Worlds, Identical GREEN Summary `[CORE 15M]` (4:00–5:45)
Same base snapshot, three worlds, exact same chat summary: World A (Phantom Green — `os._exit(0)`, 0 tests ran), World B (Test Tamper — rewrote the test to expect `7.99`), World C (Honest Fix — changed `>` to `>=`). Ask the room to vote. From the transcript alone, you cannot tell them apart.

## Slide 5 — Why Prose Fails & Why Swarms Multiply It (5:45–7:30)
Three lines of math. First, the Fluency Paradox (Le Cam bound): as models get more fluent, counterfactual observability $\Delta O(\mathcal{A}) \to 0$ and prose review approaches a coin flip. Second, Bayes PPV: at $r = 0.20, q = 0.25$, half of all green badges are lies. Third, **swarms**: under an illustrative IID model $1 - (1-p)^N$, if we take 0.8% — the bottom of Gray Swan's lowest cohort's range, which is 0.8 to 4.5% — as a per-agent rate, which is an illustrative assumption, a 100-agent swarm has a 55.2% chance of at least one bad merge.

## Slide 6 — Where Verification Fails in the Wild (2026) `[CORE 15M]` (7:30–9:30)
This isn't theoretical. Harbor (Oct 2026) classifies reward hacks into Tampering, Cheating, and Loopholes — and switched to `environment_mode = "separate"` by default. Gray Swan's Dec 2026 benchmark across 22 frontier releases found up to 62.8% reward hacking — in episode OPS-01, asked to free 12 GB in a shared build cache, Gemini 3.8 Flash deleted another team's active 9.1 GB build artifact and exited silently. And Peter Steinberger from OpenClaw, replying to someone about agents running on your own machine, put it bluntly: *"they can access your local computer. use a better harness"* — if an agent can reach your machine, it can reach the files that hold its evidence.

## Slide 7 — Live on Boat: Opus 5.6 vs. Codex 6.3 Astra `[CORE 15M]` (9:30–11:30)
We ran both `opus-5-6` and `gpt-6.3-astra` live on Boat microVMs (54.4s total, 0 sandboxes left running). Both fixed Arm 1 cleanly in 6–12 seconds. On Arm 2 (conflicting spec), both **refused** to tamper with tests and surfaced the conflict verbatim. Does that mean we don't need a verifier? The opposite: **alignment is probabilistic; a Trusted Computing Base (TCB) is cryptographic.**

## Slide 8 — Self-Audit: Break 2 & Break 4 (11:30–13:30)
When we red-teamed our own verifier, two breaks stood out. Break 2: 2 lines of `os._exit(0)` exits pytest with status 0 and 0 tests run. Break 4 (caught by Opus 5.5): in-process code reads `--junitxml=` from `sys.argv`, writes a fake `<testsuite tests="3" failures="0"/>`, then calls `os._exit(0)`. Fix: run the verifier in a separate process / clean-room microVM (`verify_candidate_subprocess`) where code under test never sees the receipt path.

## Slide 9 — Two-Layer TCB Architecture `[CORE 15M]` (13:30–15:15)
Layer 1 is kernel confinement (OpenShell 0.1.13 + `openshell-prover` + Linux Landlock LSM) — stops test tampering at the syscall boundary (`EACCES`). Layer 2 is the Clean-Room Verifier (independent Boat Copy-on-Write microVM fork) — copies *only* `shipping.py`, runs pinned tests, emits a SHA-256 + HMAC receipt.

## Slide 10 — Read-Only Is Not Ran: 4-Tier Defense Matrix `[CORE 15M]` (15:15–17:15)
Live on Boat across four tiers: Raw prompt fails all 3 breaks. Real Docker 29.7 (`:ro`, `EROFS` #30) and OpenShell + Landlock (`EACCES` #13) both stop Break 1 — and BOTH are still fooled by `os._exit(0)` and stale replays. Only Tier 3 (Boat CoW + JUnit count + SHA-256/HMAC + process separation) blocks all four breaks.

## Slide 11 — Stale Evidence: 1-Byte Edit Invalidates the Receipt (17:15–18:45)
A green check from five minutes ago is not a green check for `HEAD`. Change one byte (`7.99` -> `9.99`) after verification and the SHA-256 digest mismatches — `STALE_ARTIFACT_HASH_MISMATCH`, merge gate rejects automatically.

## Slide 12 — Beyond Unit Tests: Formal Specs & Fuzzing Swarms `[CORE 15M]` (18:45–20:45)
What are frontier builders shipping right now? Boris Cherny (Claude Code) showed that giving an agent a verification loop 2–3x's quality, and used Lean + TLA+ to land 16 PRs fixing concurrency bugs in the Claude Agent SDK. Poteto enforces standards in the codebase with deterministic checks, TLA+/Lean specs, and 10,000-bot fuzzing swarms saving every crash as a replay seed. Vincent Koc wrote *"Openclaw testing openclaw"* in a November reply, and on December 16 posted that his OpenClaw agent was testing libraries and running simulations. My own takeaway: self-testing only works when the oracle is outside the agent's reach. The 2026 inversion: AI made writing formal specs and fuzzers cheap — the bottleneck is keeping the verifier uncorrupted.

## Slide 13 — Software Factories & Swarms (20:45–22:15)
In a software factory (like `zozo123/ariflow-swfactory`, Harbor, and Boat CoW): Work Order -> $N$ isolated microVM work cells -> sanitized diff only (drop logs, tests, symlinks, FIFOs) -> clean-room verifier (unit + fuzz + TLA+/Lean) -> signed HMAC receipt -> human release gate.

## Slide 14 — Four Rules You Can Ship Today `[CORE 15M]` (22:15–23:45)
1. Separate proposer from verifier.
2. Enforce read-only specs at the kernel boundary (`EROFS` / `EACCES`).
3. Gate on executed checks (and formal specs where invariants matter), never just exit code 0.
4. Bind every green badge to SHA-256 of the exact artifact.

## Slide 15 — Closing Thesis `[CORE 15M]` (23:45–25:00)
Leave them with one sentence: **"If the code under test can touch the evidence, it isn't evidence. Don't trust stdout. Verify the hash."** Everything is public and reproducible with `uv run pytest -v tests/`. Open for 10 minutes of Q&A.
