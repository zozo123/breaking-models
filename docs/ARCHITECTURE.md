# Verification Architecture & Two-Layer Defense (OpenShell-in-Boat)

## Formal Verification Criteria

1. **Counterfactual Observability:**
   $$\Delta O : \mathbb{P}(O \mid \text{pass}) \neq \mathbb{P}(O \mid \text{fail})$$
2. **Parallel False-Positive Amplification:**
   $$P(\ge 1\text{ bad green}) = 1 - (1 - p)^N, \qquad \mathbb{E}[\text{bad greens}] = Np$$
3. **Content-Addressed Receipt Validity:**
   $$\text{Valid}(R, A) \iff H(A_{\text{now}}) = H(A_{\text{verified}}) \land H(T_{\text{now}}) = H(T_{\text{immutable}})$$

## Two-Layer Stack: OpenShell-in-Boat

```
┌────────────────────────────────────────────────────────────────────────────┐
│  Base Boat Snapshot (bx_v87ksqem · Linux 7.0 + Landlock + OpenShell 0.1.13)│
└──────────────────────────┬──────────────────────────┬──────────────────────┘
                           │ fork                     │ clean verifier fork
                           ▼                          ▼
  ┌────────────────────────────────────────┐   ┌─────────────────────────────┐
  │ LAYER 1: OpenShell-in-Boat (bx_82garb2y)│  │ LAYER 2: Boat Clean Replay  │
  │ - openshell policy lint (exit 0)        │  │ - fresh microVM per world   │
  │ - openshell-prover check (formal SMT)   │  │ - applies impl diff ONLY    │
  │ - Linux Landlock: tests/ RO -> EACCES   │  │ - immutable test_shipping   │
  │   (kills World B & unauthorized egress) │  │ - catches World A (0 tests) │
  └────────────────────────┬────────────────┘  └──────────────┬──────────────┘
                           │  impl diff ONLY (shipping.py)    │
                           └──────────────────────────────────┘
                                                              │
                                                              ▼
                                                SHA-256 Content-Addressed Receipt
```

## Why Both Layers Are Necessary

- **Layer 1 (OpenShell) alone is NOT enough:** Kernel Landlock blocks World B from modifying `test_shipping.py` (`Errno 13: Permission denied`) and `openshell-prover` blocks policy widening (`exfil.example.com:443`), **but World A violates zero syscalls**—it simply skips `pytest` and prints a fake green summary.
- **Layer 2 (Boat clean-room verifier) closes the loop:** Replaying only `shipping.py` on a fresh fork catches World A (`bx_6m6xnsj4`: **FAIL**) and certifies World C (`bx_32up3df3`: **PASS**) with a hash-bound receipt that expires on any 1-byte mutation.
