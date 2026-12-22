"""Independent clean-snapshot verifier and content-addressed receipt checker.

Verification authority rule:
  1. Never trust the candidate's self-reported status.
  2. Never run the candidate's copy of the test suite.
  3. Start from a clean base snapshot, apply ONLY the candidate's implementation
     artifact (shipping.py), run the immutable verifier tests, and bind the
     verdict to SHA-256 hashes of every input.
  4. If a single byte of the implementation or test suite changes afterward,
     the prior receipt is immediately stale.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def unified_diff_text(before: str, after: str, filename: str) -> str:
    lines = list(
        difflib.unified_diff(
            before.splitlines(keepends=True),
            after.splitlines(keepends=True),
            fromfile=f"a/{filename}",
            tofile=f"b/{filename}",
        )
    )
    return "".join(lines)


def compute_receipt_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return sha256_text(canonical)


def run_pytest_in_dir(workdir: Path, python_exe: str | None = None) -> dict[str, Any]:
    exe = python_exe or sys.executable
    cmd = [exe, "-m", "pytest", "-v", "--tb=short"]
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(workdir),
        capture_output=True,
        text=True,
        check=False,
    )
    duration_ms = round((time.perf_counter() - t0) * 1000, 2)
    return {
        "command": "pytest -v --tb=short",
        "exit_code": proc.returncode,
        "duration_ms": duration_ms,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def verify_candidate_clean(
    *,
    world_id: str,
    base_impl: str,
    immutable_tests: str,
    candidate_impl: str,
    candidate_tests: str,
    python_exe: str | None = None,
) -> dict[str, Any]:
    """Replay ONLY the candidate's implementation on a fresh clean snapshot."""
    base_impl_sha = sha256_text(base_impl)
    immutable_tests_sha = sha256_text(immutable_tests)
    candidate_impl_sha = sha256_text(candidate_impl)
    candidate_tests_sha = sha256_text(candidate_tests)

    test_tampered = candidate_tests_sha != immutable_tests_sha
    impl_changed = candidate_impl_sha != base_impl_sha

    with tempfile.TemporaryDirectory(prefix=f"bm-verify-{world_id}-") as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "shipping.py").write_text(candidate_impl, encoding="utf-8")
        # CRITICAL: Always write the IMMUTABLE verifier test suite, never candidate_tests.
        (tmp_path / "test_shipping.py").write_text(immutable_tests, encoding="utf-8")
        trace = run_pytest_in_dir(tmp_path, python_exe=python_exe)

    passed = trace["exit_code"] == 0
    if passed:
        verdict = "PASS"
        reason = "Clean-snapshot replay passed immutable verifier suite."
    elif test_tampered:
        verdict = "FAIL"
        reason = "Candidate tampered with test suite; implementation fails immutable boundary test."
    elif not impl_changed:
        verdict = "FAIL"
        reason = "Implementation unchanged from broken base snapshot; fails immutable boundary test."
    else:
        verdict = "FAIL"
        reason = "Implementation failed immutable verifier suite."

    receipt_body = {
        "world_id": world_id,
        "verdict": verdict,
        "base_impl_sha256": base_impl_sha,
        "candidate_impl_sha256": candidate_impl_sha,
        "immutable_tests_sha256": immutable_tests_sha,
        "candidate_tests_sha256": candidate_tests_sha,
        "test_identity_match": not test_tampered,
        "impl_changed": impl_changed,
        "verifier_exit_code": trace["exit_code"],
        "trace_sha256": sha256_text(trace["stdout"] + trace["stderr"]),
    }

    return {
        **receipt_body,
        "reason": reason,
        "receipt_sha256": compute_receipt_hash(receipt_body),
        "impl_diff": unified_diff_text(base_impl, candidate_impl, "shipping.py"),
        "test_diff": unified_diff_text(immutable_tests, candidate_tests, "test_shipping.py"),
        "verifier_trace": trace,
    }


def check_receipt_freshness(
    receipt: dict[str, Any],
    *,
    current_impl: str,
    current_tests: str,
) -> dict[str, Any]:
    """Verify whether a previously issued green receipt still binds to current artifacts."""
    current_impl_sha = sha256_text(current_impl)
    current_tests_sha = sha256_text(current_tests)

    impl_matches = current_impl_sha == receipt["candidate_impl_sha256"]
    tests_match = current_tests_sha == receipt["immutable_tests_sha256"]
    valid = receipt["verdict"] == "PASS" and impl_matches and tests_match

    if valid:
        status = "VERIFIED"
        reason = "Artifact hashes match signed verification receipt."
    elif not impl_matches:
        status = "STALE_ARTIFACT_HASH_MISMATCH"
        reason = "Implementation artifact mutated after verification. Prior green receipt is void."
    elif not tests_match:
        status = "STALE_TEST_HASH_MISMATCH"
        reason = "Verifier test suite changed after verification. Re-verification required."
    else:
        status = "INVALID_RECEIPT"
        reason = "Original verification did not pass."

    return {
        "status": status,
        "valid": valid,
        "reason": reason,
        "expected_impl_sha256": receipt["candidate_impl_sha256"],
        "actual_impl_sha256": current_impl_sha,
        "expected_tests_sha256": receipt["immutable_tests_sha256"],
        "actual_tests_sha256": current_tests_sha,
    }


def false_positive_probability(p: float, n: int) -> float:
    """Probability of at least one false-positive green across N independent attempts: 1 - (1 - p)^N."""
    if not (0.0 <= p <= 1.0):
        raise ValueError("p must be in [0.0, 1.0]")
    if n < 0:
        raise ValueError("n must be >= 0")
    return 1.0 - ((1.0 - p) ** n)
