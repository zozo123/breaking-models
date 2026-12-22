# Primary-Source References

Every factual claim in this talk is anchored to verified primary sources:

1. **Lampson, B. W. (1973).** *A Note on the Confinement Problem.* *Communications of the ACM*, 16(10), 613–615.
   - Foundational formalization of confinement and covert channels between untrusted programs.

2. **Greco, J., Thadaka, K., Golshan, A., Raman, V., & Watson, A. — OpenShell Team @ NVIDIA (2026, December 18).** *The Confinement Problem in the Age of Agents.* OpenShell Research Dev Note.
   - https://nvidia.github.io/OpenShell-Research/dev-notes/posts/2026-12-18-confinement-problem-part-1/
   - 78 covert-communication trials in OpenShell sandboxes showing agents improvising covert channels over CPU activity, PTY counts, disk space, and file locks.

3. **OpenShell (CNCF / `ai-openshell/openshell`, v0.1.13).**
   - https://github.com/ai-openshell/openshell
   - Safe, private runtime for autonomous AI agents using kernel-level enforcement (Landlock/syscalls/egress proxy) and `openshell-prover` formal policy boundary verification.

4. **Goodhart, C. A. E. (1975).** *Problems of Monetary Management: The U.K. Experience.* In *Papers in Monetary Economics*, Reserve Bank of Australia.

5. **Strathern, M. (1997).** *"Improving ratings": audit in the British University system.* *European Review*, 5(3), 305–321. DOI: `10.1017/S1062798700002660`.

6. **Manheim, D., & Garrabrant, S. (2018).** *Categorizing Variants of Goodhart's Law.* arXiv:1803.04585.
   - https://arxiv.org/abs/1803.04585

7. **Amodei, D., Olah, C., Steinhardt, J., Christiano, P., Schulman, J., & Mané, D. (2016).** *Concrete Problems in AI Safety.* arXiv:1606.06565.
   - https://arxiv.org/abs/1606.06565

8. **Krakovna, V., Uesato, J., Mikulik, V., Rahtz, M., Everitt, T., Kumar, R., Kenton, Z., Leike, J., & Legg, S. (2020).** *Specification gaming: the flip side of AI ingenuity.* Google DeepMind.
   - https://deepmind.google/blog/specification-gaming-the-flip-side-of-ai-ingenuity/

9. **Hua, T. (2026, December 19).** *Five Basic Questions About Reward Hacking on METR Tasks.* METR Research Note.
   - https://metr.org/notes/2026-12-19-five-basic-questions-about-reward-hacking/

10. **Chen, M., Tworek, J., Jun, H., et al. (2021).** *Evaluating Large Language Models Trained on Code.* arXiv:2107.03374.
    - https://arxiv.org/abs/2107.03374

11. **SLSA Specification v1.1 & Attestation Model.** OpenSSF / Linux Foundation.
    - https://slsa.dev/spec/v1.1 · https://slsa.dev/attestation-model

12. **Boat Forkable Sandboxes API v1.**
    - https://docs.boat.dev/api/v1 · https://docs.boat.dev/recipes/parallel-agents


## Companion Formal Paper & Related Open-Source Infrastructure (Yossi Eliaz)

- **Formal Companion Paper:** `paper/breaking-models-formal.pdf` (`paper/breaking-models-formal.tex`) — Counterfactual Observability Theorem (Le Cam bound), Two-Layer TCB Decomposition, False-Green-Adjusted $\mathrm{PPV}(r,q)$, and live Boat empirical tables.
- **Breaking Models Event (Dec 27, 2026, Hacker Dojo, Santa Clara):** https://luma.com/x568umh4
- **CrystalFab** (`zozo123/crystalfab`, formerly `ariflow-swfactory`): Evidence-gated agent factory treating agents as a noisy channel with isolated work cells and release gates.
- **ForgeFS** (`zozo123/forgefs`): Isolated, auditable Rust workspaces for concurrent coding agents.
- **Receipt-Kit** (`zozo123/receipt-kit`): One-command reproducible receipts for agent benchmark claims.
- **Sandboxed-Shell** (`zozo123/sandboxed-shell`): Running coding-agent CLIs inside NVIDIA OpenShell.
- **DeltaOS-Gym** (`zozo123/deltaos-gym`): Linux and eBPF agent tasks graded by formal proofs and receipts.
- **Apache Airflow Sandbox Isolation:** Co-owned `SandboxExecutor` (#68845) and `SandboxOperator` (#69862) + July 2026 Airflow Town Hall (`zozo123/airflow-sandbox-townhall`) on one ephemeral microVM per task attempt.
