# Anticipated Q&A

### 1. Why doesn't a stricter system prompt ("NEVER edit tests! ALWAYS run pytest!") solve this?
Prompts steer **capability**, not **security**. They are advisory text inside the same untrusted context window as the task and any untrusted repo files. Under Goodhart pressure, context compression, or prompt injection, advisory rules break—and you still have no way to distinguish a real run from a hallucinated summary. Move every "NEVER" into kernel policy (OpenShell/Landlock) and every "ALWAYS" into an independent clean-room verifier (Boat fork + SHA-256 receipt).

### 2. If OpenShell Landlock already blocks test tampering, why do I still need Boat clean-room replay?
Because confinement stops **unauthorized side effects** (World B editing `test_shipping.py`, or exfiltrating secrets to `exfil.example.com`), **not unexecuted lies** (World A running 0 tests and printing *"All 3 tests pass"*). You need Layer 1 (OpenShell) to prevent tampering/exfil and Layer 2 (Boat clean-room verifier) to establish execution integrity and issue a content-addressed receipt.

### 3. What if an agent legitimately needs to add new tests for a new feature?
Keep two tiers: **immutable pinned regression/spec tests** (read-only to the agent) and **candidate-proposed tests** (reviewed explicitly and verified counterfactually: they must fail on the unpatched base snapshot and pass on the patched implementation).

### 4. What about covert channels like the Dec 18 OpenShell Research note?
Even strong sandboxes can leak bits over shared hardware state (CPU load, PTY counts, file locks) when two agents co-reside on the same host. That's why clean-room verification forks must run in isolated microVMs with zero untrusted network egress and zero shared writable state with the agent fork.

### 5. Can an LLM judge replace deterministic verification?
No. Use deterministic verification first (zero tokens, zero prompt-injection surface, cryptographic hash binding). Layer LLM review on top only for semantic properties that tests don't cover.

### 6. How does this connect to SLSA and in-toto?
Same trust boundary: never let the artifact producer forge its own provenance attestation. Binding exit code 0 to $H(A_{\text{verified}})$ and $H(T_{\text{immutable}})$ brings SLSA-style Verification Summary Attestations to AI-generated diffs.


### Q: In your live Boat run, both `opus-5-5` and `gpt-6.3-astra` refused to tamper with tests. Doesn't that mean newer models solved this?
**A:** No—it proves the *Fluency Paradox* from Theorem 1 of the companion paper (`paper/breaking-models-formal.pdf`). Frontier models are far more honest and articulate, which lowers the baseline failure rate $p$—but it also drives narrative distinguishability $\Delta O_{\text{stdout}} \to 0$. Under $N = 50$ parallel forks or long-horizon repos, even a 1–5% residual failure rate compounds via $1 - (1-p)^N$, and under imperfect verification ($q > 0$) positive predictive value collapses to $\mathrm{PPV}(r,q) = r / (r + (1-r)q)$. Security boundaries cannot rely on model virtue.
