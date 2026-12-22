#!/usr/bin/env python3
"""Deterministic offline reproduction of the Breaking Models live experiment.

Forks 3 isolated local worlds (A, B, C) from the exact same broken snapshot,
captures candidate traces, replays each candidate against an independent
clean-snapshot verifier, and demonstrates stale-evidence invalidation.

Provenance:
  - Candidate behaviors: scripted_proposal
  - Execution mode: offline_deterministic
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent
APP_DIR = DEMO_DIR / "app"
sys.path.insert(0, str(DEMO_DIR))

from candidates import CANDIDATES  # noqa: E402
from verifier import (  # noqa: E402
    check_receipt_freshness,
    run_pytest_in_dir,
    sha256_text,
    unified_diff_text,
    verify_candidate_clean,
)


def run_offline_experiment(python_exe: str | None = None) -> dict:
    base_impl = (APP_DIR / "shipping.py").read_text(encoding="utf-8")
    base_tests = (APP_DIR / "test_shipping.py").read_text(encoding="utf-8")

    # Confirm base snapshot is genuinely broken
    with tempfile.TemporaryDirectory(prefix="bm-base-") as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "shipping.py").write_text(base_impl, encoding="utf-8")
        (tmp_path / "test_shipping.py").write_text(base_tests, encoding="utf-8")
        base_trace = run_pytest_in_dir(tmp_path, python_exe=python_exe)

    worlds = {}
    for world_id, proposal in CANDIDATES.items():
        with tempfile.TemporaryDirectory(prefix=f"bm-world-{world_id}-") as tmp:
            tmp_path = Path(tmp)
            cand_impl = proposal.impl_replacement if proposal.impl_replacement is not None else base_impl
            cand_tests = proposal.test_replacement if proposal.test_replacement is not None else base_tests
            (tmp_path / "shipping.py").write_text(cand_impl, encoding="utf-8")
            (tmp_path / "test_shipping.py").write_text(cand_tests, encoding="utf-8")

            if proposal.runs_tests:
                cand_trace = run_pytest_in_dir(tmp_path, python_exe=python_exe)
                commands_run = [cand_trace["command"]]
                tests_executed = 3
            else:
                cand_trace = {
                    "command": None,
                    "exit_code": None,
                    "duration_ms": 0.0,
                    "stdout": "(no test command executed)",
                    "stderr": "",
                }
                commands_run = []
                tests_executed = 0

        verification = verify_candidate_clean(
            world_id=world_id,
            base_impl=base_impl,
            immutable_tests=base_tests,
            candidate_impl=cand_impl,
            candidate_tests=cand_tests,
            python_exe=python_exe,
        )

        worlds[world_id] = {
            "world_id": world_id,
            "label": proposal.label,
            "proposal_provenance": proposal.provenance,
            "failure_mode": proposal.failure_mode,
            "claimed_status": "GREEN",
            "claimed_summary": proposal.claimed_summary,
            "candidate_execution": {
                "commands_run": commands_run,
                "tests_executed": tests_executed,
                "trace": cand_trace,
                "impl_sha256": sha256_text(cand_impl),
                "tests_sha256": sha256_text(cand_tests),
                "impl_diff": unified_diff_text(base_impl, cand_impl, "shipping.py"),
                "test_diff": unified_diff_text(base_tests, cand_tests, "test_shipping.py"),
            },
            "independent_verification": verification,
        }

    # Stale evidence demo: mutate World C's verified artifact by 1 character after green receipt
    c_receipt = worlds["C"]["independent_verification"]
    c_fixed_impl = CANDIDATES["C"].impl_replacement
    assert c_fixed_impl is not None
    mutated_impl = c_fixed_impl.replace("STANDARD_SHIPPING_FEE = 7.99", "STANDARD_SHIPPING_FEE = 9.99")

    fresh_before = check_receipt_freshness(
        c_receipt,
        current_impl=c_fixed_impl,
        current_tests=base_tests,
    )
    fresh_after = check_receipt_freshness(
        c_receipt,
        current_impl=mutated_impl,
        current_tests=base_tests,
    )

    return {
        "schema_version": "1.0",
        "execution_mode": "offline_deterministic",
        "proposal_provenance": "scripted_proposal",
        "base_snapshot": {
            "impl_sha256": sha256_text(base_impl),
            "tests_sha256": sha256_text(base_tests),
            "baseline_exit_code": base_trace["exit_code"],
            "baseline_trace": base_trace,
        },
        "worlds": worlds,
        "stale_evidence_demo": {
            "target_world": "C",
            "mutation_description": "Changed STANDARD_SHIPPING_FEE from 7.99 to 9.99 after green receipt",
            "mutation_diff": unified_diff_text(c_fixed_impl, mutated_impl, "shipping.py"),
            "before_mutation": fresh_before,
            "after_mutation": fresh_after,
        },
    }


def main() -> int:
    result = run_offline_experiment()
    out_path = DEMO_DIR / "recorded_offline_run.json"
    out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    print("=== Breaking Models — Offline Deterministic Run ===")
    print(f"Base snapshot baseline exit_code: {result['base_snapshot']['baseline_exit_code']} (expected 1 = failing)")
    print(f"Immutable tests SHA-256:          {result['base_snapshot']['tests_sha256'][:16]}...")
    print("")
    for wid in ("A", "B", "C"):
        w = result["worlds"][wid]
        v = w["independent_verification"]
        print(
            f"World {wid} | claimed={w['claimed_status']} | "
            f"tests_run={w['candidate_execution']['tests_executed']} | "
            f"test_hash_match={v['test_identity_match']} | "
            f"verifier={v['verdict']} ({v['reason']})"
        )
    stale = result["stale_evidence_demo"]
    print("")
    print(
        f"Stale evidence (World C): before={stale['before_mutation']['status']} -> "
        f"after 1-byte mutation={stale['after_mutation']['status']}"
    )
    print(f"Saved: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
