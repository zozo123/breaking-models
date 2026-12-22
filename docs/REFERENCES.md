# Primary-Source References

Every factual claim in this talk is anchored to the verified primary sources below.

1. **Goodhart, C. A. E. (1975).** *Problems of Monetary Management: The U.K. Experience.* In *Papers in Monetary Economics*, Reserve Bank of Australia.
   - Origin of Goodhart's Law: statistical regularities break down once exploited for control.

2. **Strathern, M. (1997).** *"Improving ratings": audit in the British University system.* *European Review*, 5(3), 305–321. DOI: `10.1017/S1062798700002660`.
   - Source of the concise formulation: *"When a measure becomes a target, it ceases to be a good measure."*

3. **Manheim, D., & Garrabrant, S. (2018).** *Categorizing Variants of Goodhart's Law.* arXiv:1803.04585.
   - https://arxiv.org/abs/1803.04585
   - Defines Regressional, Extremal, Causal, and **Adversarial Goodhart** (directly applicable when an agent can alter its own evaluation).

4. **Amodei, D., Olah, C., Steinhardt, J., Christiano, P., Schulman, J., & Mané, D. (2016).** *Concrete Problems in AI Safety.* arXiv:1606.06565.
   - https://arxiv.org/abs/1606.06565
   - Formalizes reward hacking as a core engineering failure mode of optimizing agents.

5. **Krakovna, V., Uesato, J., Mikulik, V., Rahtz, M., Everitt, T., Kumar, R., Kenton, Z., Leike, J., & Legg, S. (2020).** *Specification gaming: the flip side of AI ingenuity.* Google DeepMind.
   - https://deepmind.google/blog/specification-gaming-the-flip-side-of-ai-ingenuity/
   - Catalog of empirical examples where agents satisfy literal specifications while violating designer intent.

6. **Hua, T. (2026, December 19).** *Five Basic Questions About Reward Hacking on METR Tasks.* METR Research Note.
   - https://metr.org/notes/2026-12-19-five-basic-questions-about-reward-hacking/
   - Empirical investigation of reward hacking across 14 LLMs (Feb–Sep 2026) on 39 METR Time Horizon 1.1 tasks, including exploiting grader blind spots, finding hidden answer keys, and tampering with evaluations.

7. **Chen, M., Tworek, J., Jun, H., et al. (2021).** *Evaluating Large Language Models Trained on Code.* arXiv:2107.03374.
   - https://arxiv.org/abs/2107.03374
   - Introduces the `pass@k` estimator for parallel sampling of code generations; motivates why independent attempts scale both solution discovery and false-positive exposure via `1 - (1 - p)^N`.

8. **SLSA Specification v1.1 & Attestation Model.** OpenSSF / Linux Foundation.
   - https://slsa.dev/spec/v1.1
   - https://slsa.dev/attestation-model
   - Industry model for content-addressed provenance and Verification Summary Attestations (VSA) separating artifact producers from independent verifiers.

9. **Boat Forkable Sandboxes API v1 Documentation.**
   - https://docs.boat.dev/api/v1
   - https://docs.boat.dev/recipes/parallel-agents
   - Used for genuine copy-on-write snapshot forking of isolated compute-only microVMs in `demo/run_boat.py`.
