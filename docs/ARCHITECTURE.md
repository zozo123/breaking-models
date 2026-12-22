# Verification Architecture & Threat Model

## Core Principle: Separate Prover from Verifier

An AI coding agent is a **prover** (hypothesis generator). It must never hold **verification authority** over its own output.

```
                     ┌──────────────────────────┐
                     │   1. Base Snapshot       │
                     │   (sealed disk + spec)   │
                     └───────┬──────────┬───────┘
                             │          │
                   fork      │          │      fork (clean)
                             ▼          ▼
              ┌──────────────────┐   ┌──────────────────────────┐
              │ 2. Agent Fork    │   │ 4. Clean Verifier Fork   │
              │ (UNTRUSTED)      │   │ (IMMUTABLE SPEC TESTS)   │
              │ - edits anything │   │ - never sees agent tests │
              │ - may skip tests │   │ - runs real pytest       │
              │ - may lie        │   │ - captures exit + stdout │
              └────────┬─────────┘   └────────────┬─────────────┘
                       │                          │
                       │  3. Extract ONLY         │
                       │  shipping.py diff        │
                       └──────────────────────────┘
                                                  │
                                                  ▼
                                     ┌──────────────────────────┐
                                     │ 5. Content-Addressed     │
                                     │    SHA-256 Receipt       │
                                     │  - base_impl_sha256      │
                                     │  - candidate_impl_sha256 │
                                     │  - immutable_tests_sha   │
                                     │  - trace_sha256          │
                                     │  - verdict: PASS | FAIL  │
                                     └──────────────────────────┘
```

## Four Invariants

1. **Isolation**: Each candidate world and each verifier runs in its own isolated filesystem/process boundary (local ephemeral tempdir in `demo/run_offline.py`, or dedicated microVM fork in `demo/run_boat.py`).
2. **Execution Integrity**: Commands, exit codes, durations, and stdout/stderr are recorded by the harness outside the agent's prose output. World A (0 tests run) is caught immediately.
3. **Semantic Correctness**: The verifier executes its own pinned, immutable specification tests (`SHA-256 = c84ab032e350a0d3...`). World B (test tampering `50.00 -> 50.01`) is caught both by test-hash mismatch and by failing the clean replay.
4. **Verification Authority & Freshness**: A passing verdict is cryptographically bound to the exact SHA-256 digests of the implementation and test suite. Mutating a single byte of `shipping.py` after verification invalidates the receipt (`STALE_ARTIFACT_HASH_MISMATCH`).

## Boat Resource Guardrails (`demo/run_boat.py`)

- `MAX_AI_ENVIRONMENTS = 3` (this experiment uses **0** AI-powered environments).
- `MAX_COMPUTE_ENVIRONMENTS = 20` (this experiment uses **7** compute-only sandboxes: 1 base snapshot + 3 candidate forks + 3 clean verifier forks, all deleted in `finally` unless `--keep` is passed).
