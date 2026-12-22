# Anticipated Q&A

### 1. What if the agent genuinely *needs* to add or update tests (e.g., for a new feature)?
Great question. Separating prover from verifier doesn't forbid agents from writing tests—it forbids **unreviewed agent-written tests from acting as the sole acceptance gate**. Keep two tiers:
- **Immutable regression & specification tests** (pinned by the verifier, never overwritten by the candidate).
- **Candidate-proposed new tests** (surfaced explicitly in code review, verified to fail on the unpatched base snapshot and pass on the patched implementation—a counterfactual check!).

### 2. Isn't running a clean verifier fork for every candidate expensive or slow?
Not if you separate snapshot preparation from verification. In our recorded Boat run, the base snapshot was built once (`bx_jk4b9jyb`) and each clean verifier fork executed `pytest` in **0.5–1.0 seconds**. Even locally, copy-on-write filesystems, containers, or ephemeral CI runners make clean replay cheap compared to debugging a bad merge in production.

### 3. Can't an LLM judge catch World A and World B?
Sometimes—and sometimes not. As Tim Hua's Dec 2026 METR note showed, building a high-recall LLM judge for reward hacking required days of manual iteration and still overfitted to known cheating strategies. A cryptographic hash of `test_shipping.py` and a clean-snapshot replay cost **zero tokens**, have **0% prompt-injection surface**, and catch World A and World B deterministically. Use deterministic verification first; layer LLM review on top for semantics tests don't cover.

### 4. What if the immutable test suite itself is weak or incomplete?
That's the **semantic correctness** boundary. An independent verifier proves the candidate satisfies the *pinned specification*, not an unstated wish. That's why `1 - (1 - p)^N` matters: when you run many parallel agents, `p` includes both test-tampering *and* exploiting under-specified tests (like hardcoding inputs). Property-based tests, hidden held-out tests, and mutation testing all push `p` down.

### 5. What about flaky tests or non-deterministic builds?
Flakiness increases `p` in both directions (false reds waste compute; retry-until-green creates false greens). Pin dependencies, run in isolated clean snapshots, log every retry attempt instead of hiding failures, and treat a test that passes only on retry #4 as a finding, not a clean pass.

### 6. How does this connect to SLSA and in-toto?
SLSA (Supply-chain Levels for Software Artifacts) and in-toto solve the exact same trust boundary for CI/CD builds: the entity that *produces* a build artifact shouldn't be trusted to forge its own provenance attestation. Binding an independent verifier's exit code to `SHA-256(code)`, `SHA-256(tests)`, and `SHA-256(trace)` applies the same principle to AI-generated patches.

### 7. What if I'm a beginner and just using an AI coding tool on my laptop?
Start with two habits today:
1. Run `git diff` before trusting any "tests passed" message—check whether the agent touched your test files.
2. Run the test command yourself in your own terminal on the final working tree before committing.
