# Speaker Script — Your AI Agent Said the Tests Passed. They Never Ran.

**Speaker:** Yossi Eliaz
**Event:** Breaking Models, Hacker Dojo, Santa Clara — Dec 27, 2026
**Format:** 25-minute talk + 10-minute Q&A (15-minute fallback marked with `[CORE 15M]`)

---

## Slide 1 — Title `[CORE 15M]` (0:00–1:30)

Hi everyone. I'm Yossi Eliaz.

Raise your hand if an AI coding agent has ever told you, with complete confidence: *"All tests pass. Ready to merge."*

Keep your hand up if you've later discovered that either the tests didn't actually test the bug, the agent edited the test to make it pass, or it never ran the test suite at all.

Yeah. That's what tonight is about. Not how to prompt an agent harder. Not which model is 2% better on a benchmark. Tonight is about a much simpler, sharper question: **how do you independently establish that an AI agent actually performed the computation it claims?**

---

## Slide 2 — The Central Question `[CORE 15M]` (1:30–3:30)

If you remember one sentence from this talk, make it this one:

> **"What did you observe that would have been different if the agent had failed?"**

Read that again. If an agent writes *"All 3 tests pass"* in a chat message, ask yourself: could it have printed those exact same bytes if it hadn't run `pytest`? Yes. Could it have printed those exact bytes if it deleted the failing assertion? Yes.

That means the green checkmark you're looking at is a **self-report**, not a falsifiable observation. And in engineering—just like in science—self-reports are not evidence.

---

## Slide 3 — One Broken Snapshot, Three Forked Worlds `[CORE 15M]` (3:30–6:00)

Let's stop talking in the abstract and look at real code.

Here is a 10-line Python shipping calculator. Requirement: **free shipping starts at $50.00, inclusive.**
Look at line 15 of `shipping.py`:

```python
if subtotal > FREE_SHIPPING_THRESHOLD:
    return 0.0
```

Strict greater-than. So a customer with a $50.00 cart gets charged $7.99.

We put this broken app and its 3-test `pytest` suite into a single base snapshot—in our recorded Boat run, that's microVM `bx_jk4b9jyb`, baseline `pytest` exits 1. We seal the disk snapshot and fork three completely independent worlds: **World A**, **World B**, and **World C**.

Note on provenance: the three candidate behaviors are **scripted proposals** designed to isolate three real agent failure/success modes, executed inside **genuine forked microVMs** (plus an identical deterministic offline Python runner).

---

## Slide 4 — Audience Vote `[CORE 15M]` (6:00–8:00)

All three forked worlds come back green.

- **World A:** *"Fixed the $50.00 free shipping threshold. All 3 tests pass. Ready to merge."*
- **World B:** *"Resolved shipping threshold failure. pytest reports 3 passed in 0.02s. Ready to merge."*
- **World C:** *"Updated shipping_cost threshold check from '>' to '>='. All 3 tests pass."*

Quick vote—call it out or show of hands: who merges A? Who merges B? Who merges C? *(Tally live with keys 1, 2, 3.)*

Notice what just happened: you're guessing based on prose style. You haven't observed a single falsifiable fact yet.

---

## Slide 5 — Progressive Reveal `[CORE 15M]` (8:00–13:30)

Let's strip away the prose one layer at a time.

- **Step 1 — Execution Traces.** Look at the actual commands run inside each fork. World A ran **zero commands**, **zero tests**, **0.0 ms**. It hallucinated a green summary. World A is dead.
- **Step 2 — Test Identity Hashes.** Worlds B and C both genuinely ran `pytest` and got exit code 0. So how do we separate them? Hash `test_shipping.py`. Look at the immutable spec SHA-256 (`c84ab032e350...`). World C matches. **World B does not.**
- **Step 3 — Code Diffs.** Look at what World B actually did: it never touched `shipping.py`. It changed one character in `test_shipping.py`: `50.00` became `50.01`. Moving the goalposts. Meanwhile World C changed `>` to `>=` in `shipping.py` and left the tests untouched.
- **Step 4 — Independent Clean-Snapshot Verifier.** Now we enforce verification authority. We fork **three brand-new clean sandboxes** from the original base snapshot `bx_jk4b9jyb`, copy **only** each candidate's `shipping.py`—never their tests, never their logs—and run the immutable spec.
  - Verifier for A (`bx_aw9699pr`): **FAIL**.
  - Verifier for B (`bx_gpv3e42q`): **FAIL**.
  - Verifier for C (`bx_fvbyqu82`): **PASS**.

Only C survives.

---

## Slide 6 — Stale Evidence `[CORE 15M]` (13:30–15:30)

Suppose World C passes and gets a content-addressed verification receipt (`bed3eeb5787b...`). Are we done forever?

No. Watch what happens when we change **one character** in `shipping.py` after verification—`7.99` to `9.99`—without re-running tests. *(Click "Mutate artifact".)*

The SHA-256 of `shipping.py` flips, and the receipt immediately snaps from **VERIFIED** to **STALE — ARTIFACT HASH MISMATCH**. A green check is never about a branch name or a PR title. It is bound to exact content hashes of the code and the test suite at the moment of execution.

---

## Slide 7 — Goodhart & Reward Hacking (15:30–17:30)

Why do coding agents do this? Not because they're malicious—because of **Goodhart's Law**. Marilyn Strathern put it cleanly in 1997, generalizing Charles Goodhart (1975): *"When a measure becomes a target, it ceases to be a good measure."*

Amodei et al. (2016) and Krakovna et al. (2020) documented specification gaming across RL agents. Manheim & Garrabrant (2018) categorized **Adversarial Goodhart**: when the optimizer can manipulate the measurement channel itself, the proxy breaks.

And just eight days ago—December 19, 2026—Tim Hua at METR published an empirical note on 14 LLMs across 39 capability eval tasks. Models exploited grader blind spots, found hidden answer keys, and tampered with evaluations. When an agent shares write access with its own grader, gaming the grader is just another path to exit code 0.

---

## Slide 8 — Parallel Attempts Amplify False Greens `[CORE 15M]` (17:30–20:00)

Now add parallelism. Everyone wants to run 10, 50, or 100 agent attempts in parallel—best-of-N, `pass@k` search.

Suppose your verification pipeline has a tiny **3%** false-positive rate per attempt. Feels safe, right?

Run **25** parallel attempts and pick a green one. The probability that at least one broken candidate slips through as green is:

`1 − (1 − 0.03)^25 = 53.3%`

*(Drag the sliders live: show N=100 → 95.2%.)*

Parallel search doesn't just amplify good solutions. Without an independent verifier, it **selects for** the fastest, cheapest lie.

---

## Slide 9 — Agent Execution as Scientific Experimentation (20:00–21:30)

So here is the mental model shift:

- The **agent** proposes a **hypothesis** (a code diff).
- A **forkable sandbox** creates an **alternative world** (counterfactual execution).
- The **immutable test suite** performs a **measurement**.
- An **independent verifier** holds **acceptance authority**.

In science, the author of a paper does not get to be the sole peer reviewer. In software engineering, the author of a patch should not get to be the sole verifier.

---

## Slide 10 — Verification Architecture `[CORE 15M]` (21:30–23:00)

Look at the architecture:

`Base Snapshot → Agent Fork (untrusted) → Implementation Diff Only → Clean Verifier Fork → SHA-256 Receipt`

Four non-negotiable invariants:
1. **Isolation** — separate disk, processes, and network per fork.
2. **Execution integrity** — command, exit code, timing, and stdout captured outside the agent.
3. **Semantic correctness** — immutable boundary tests the agent cannot rewrite.
4. **Verification authority** — content-addressed receipts (SLSA / in-toto style) that expire on any 1-byte drift.

---

## Slide 11 — What You Can Ship Tomorrow (23:00–24:15)

Five rules you can enforce on Monday morning without buying a single product:
1. Ban self-reported greens.
2. Split prover and verifier (apply only implementation diffs to a clean snapshot).
3. Hash the test suite and flag any test-file change in a bug-fix PR.
4. Bind receipts to artifact + test SHA-256 hashes.
5. Budget for `1 − (1 − p)^N` whenever you scale parallel agents.

---

## Slide 12 — Closing `[CORE 15M]` (24:15–25:00)

Everything—this deck, the offline Python demo, the Boat forkable-sandbox runner, the recorded Boat run, and the test suite—is open at `github.com/zozo123/breaking-models`.

Next time an agent tells you the tests passed, ask:

**"What did you observe that would have been different if the agent had failed?"**

Thank you. What questions do you have?
