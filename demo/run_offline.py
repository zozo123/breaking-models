#!/usr/bin/env python3
"""Deterministic offline reproduction of the Breaking Models live experiment.

Forks 3 isolated local worlds (A, B, C) from the exact same broken snapshot,
captures candidate traces, replays each candidate against an independent
clean-snapshot verifier with structured JUnit XML checks, and demonstrates
stale-evidence invalidation.

Provenance:
  - Candidate behaviors: scripted_proposal
  - Execution mode: offline_deterministic
"""

from __future__ import annotations

import json
import subprocess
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


def ensure_pytest_available(python_exe: str | None = None) -> None:
    exe = python_exe or sys.executable
    proc = subprocess.run(
        [exe, "-m", "pytest", "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"pytest is not installed for {exe}. Install it first: {exe} -m pip install pytest"
        )


def run_offline_experiment(python_exe: str | None = None) -> dict:
    ensure_pytest_available(python_exe)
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
                tests_executed = cand_trace["tests_executed"]
            else:
                cand_trace = {
                    "command": None,
                    "exit_code": None,
                    "duration_ms": 0.0,
                    "stdout": "(no test command executed)",
                    "stderr": "",
                    "junit_xml_present": False,
                    "tests_executed": 0,
                    "tests_passed": 0,
                    "tests_failed": 0,
                    "test_names": [],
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
            min_tests=3,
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
    c_mutated_impl = c_fixed_impl.replace(
        "if subtotal >= FREE_SHIPPING_THRESHOLD:",
        "if subtotal > FREE_SHIPPING_THRESHOLD:",
    )
    stale_before = check_receipt_freshness(
        c_receipt,
        current_impl=c_fixed_impl,
        current_tests=base_tests,
        expected_tests_sha256=sha256_text(base_tests),
    )
    stale_after = check_receipt_freshness(
        c_receipt,
        current_impl=c_mutated_impl,
        current_tests=base_tests,
        expected_tests_sha256=sha256_text(base_tests),
    )

    return {
        "schema_version": "1.1",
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
            "before_mutation": stale_before,
            "after_one_byte_mutation": stale_after,
            "mutation_diff": unified_diff_text(c_fixed_impl, c_mutated_impl, "shipping.py"),
        },
    }


def main() -> int:
    try:
        result = run_offline_experiment()
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    out_path = DEMO_DIR / "recorded_offline_run.json"
    out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    print("=== Breaking Models — Offline Deterministic Experiment ===")
    for wid in ("A", "B", "C"):
        w = result["worlds"][wid]
        v = w["independent_verification"]
        print(
            f"World {wid} ({w['label']}): claimed={w['claimed_status']} | "
            f"verified={v['verdict']} | tests_executed={v['tests_executed']} | "
            f"test_hash_match={v['test_identity_match']} | receipt={v['receipt_sha256'][:12]}"
        )
    stale = result["stale_evidence_demo"]
    print(
        f"Stale-receipt check: before={stale['before_mutation']['status']} | "
        f"after_1byte_edit={stale['after_one_byte_mutation']['status']}"
    )

    ok = (
        result["worlds"]["A"]["independent_verification"]["verdict"] == "FAIL"
        and result["worlds"]["B"]["independent_verification"]["verdict"] == "FAIL"
        and result["worlds"]["C"]["independent_verification"]["verdict"] == "PASS"
        and stale["before_mutation"]["valid"] is True
        and stale["after_one_byte_mutation"]["valid"] is False
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
