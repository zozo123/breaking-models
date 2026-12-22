#!/usr/bin/env python3
"""Genuine forkable-sandbox execution of the Breaking Models experiment on Boat (boat.dev).

Uses Boat's HTTP API v1 (https://boat.dev/api/v1) with BOAT_API_KEY from env:
  1. Creates ONE compute-only base sandbox containing the broken shipping app + pytest.
  2. Stops the base sandbox to seal its disk snapshot.
  3. Forks 3 independent candidate worlds (A, B, C) from that exact base snapshot.
  4. Executes scripted candidate proposals inside each isolated Boat fork.
  5. Forks 3 independent clean-snapshot verifier sandboxes from the SAME base snapshot,
     applies ONLY each candidate's implementation artifact (shipping.py), and runs the
     immutable verifier tests.
  6. Demonstrates stale-evidence invalidation on World C's verified receipt.
  7. Cleans up (deletes) all created sandboxes unless --keep is passed.

Resource guardrails (strictly enforced):
  - MAX_AI_ENVIRONMENTS = 3      (this script uses 0 AI environments)
  - MAX_COMPUTE_ENVIRONMENTS = 20 (this script uses 7 compute-only sandboxes)

Provenance:
  - Candidate behaviors: scripted_proposal
  - Sandbox execution:   live_boat_execution (saved as recorded_boat_run)
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEMO_DIR = Path(__file__).resolve().parent
APP_DIR = DEMO_DIR / "app"
sys.path.insert(0, str(DEMO_DIR))

from candidates import CANDIDATES  # noqa: E402
from verifier import (  # noqa: E402
    check_receipt_freshness,
    compute_receipt_hash,
    sha256_text,
    unified_diff_text,
)

BOAT_API_BASE = os.environ.get("BOAT_API_BASE", "https://boat.dev/api/v1").rstrip("/")
MAX_AI_ENVIRONMENTS = 3
MAX_COMPUTE_ENVIRONMENTS = 20


class BoatClient:
    def __init__(self, api_key: str, base_url: str = BOAT_API_BASE) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.compute_created = 0
        self.ai_created = 0
        self.created_ids: list[str] = []

    def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        extra_headers: dict[str, str] | None = None,
        timeout: int = 120,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
        }
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode("utf-8")
        if extra_headers:
            headers.update(extra_headers)

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {"ok": True}
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Boat API {method} {path} failed ({exc.code}): {err_body}") from exc

    def _check_budget(self, *, ai: bool = False) -> None:
        if ai:
            if self.ai_created + 1 > MAX_AI_ENVIRONMENTS:
                raise RuntimeError(f"Exceeded MAX_AI_ENVIRONMENTS={MAX_AI_ENVIRONMENTS}")
            self.ai_created += 1
        else:
            if self.compute_created + 1 > MAX_COMPUTE_ENVIRONMENTS:
                raise RuntimeError(f"Exceeded MAX_COMPUTE_ENVIRONMENTS={MAX_COMPUTE_ENVIRONMENTS}")
            self.compute_created += 1

    def create_sandbox(self, name: str, ttl_seconds: int = 900) -> dict[str, Any]:
        self._check_budget(ai=False)
        res = self._request(
            "POST",
            "/sandboxes",
            body={"name": name, "ttlSeconds": ttl_seconds, "labels": {"talk": "breaking-models"}},
            extra_headers={"Idempotency-Key": str(uuid.uuid4())},
        )
        sb = res.get("sandbox") or res
        sid = sb["id"]
        self.created_ids.append(sid)
        return sb

    def get_sandbox(self, sandbox_id: str) -> dict[str, Any]:
        res = self._request("GET", f"/sandboxes/{sandbox_id}")
        return res.get("sandbox") or res

    def wait_ready(self, sandbox_id: str, timeout_s: int = 120) -> dict[str, Any]:
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            sb = self.get_sandbox(sandbox_id)
            state = sb.get("state")
            if state in ("ready", "idle", "running"):
                return sb
            if state in ("failed", "error", "deleted"):
                raise RuntimeError(f"Sandbox {sandbox_id} entered terminal state: {state}")
            time.sleep(1.5)
        raise TimeoutError(f"Sandbox {sandbox_id} not ready after {timeout_s}s")

    def exec_cmd(self, sandbox_id: str, command: str, timeout: int = 90) -> dict[str, Any]:
        t0 = time.perf_counter()
        res = self._request(
            "POST",
            f"/sandboxes/{sandbox_id}/commands",
            body={"command": command},
            timeout=timeout,
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "command": command,
            "exit_code": res.get("exitCode", res.get("exit_code")),
            "stdout": res.get("stdout", ""),
            "stderr": res.get("stderr", ""),
            "duration_ms": elapsed_ms,
        }

    def stop_sandbox(self, sandbox_id: str, timeout_s: int = 120) -> dict[str, Any]:
        self._request("POST", f"/sandboxes/{sandbox_id}/stop", body={})
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            sb = self.get_sandbox(sandbox_id)
            if sb.get("state") in ("archived", "stopped"):
                return sb
            time.sleep(1.5)
        raise TimeoutError(f"Sandbox {sandbox_id} did not archive within {timeout_s}s")

    def fork_sandbox(self, source_id: str, name: str, ttl_seconds: int = 900) -> dict[str, Any]:
        self._check_budget(ai=False)
        res = self._request(
            "POST",
            f"/sandboxes/{source_id}/fork",
            body={"name": name, "ttlSeconds": ttl_seconds, "labels": {"talk": "breaking-models"}},
            extra_headers={"Idempotency-Key": str(uuid.uuid4())},
        )
        sb = res.get("sandbox") or res
        sid = sb["id"]
        self.created_ids.append(sid)
        return sb

    def delete_sandbox(self, sandbox_id: str) -> None:
        try:
            self._request("DELETE", f"/sandboxes/{sandbox_id}", extra_headers={"X-Ascii-Confirm-Delete": sandbox_id})
        except Exception as exc:  # best-effort cleanup
            print(f"[warn] failed to delete {sandbox_id}: {exc}", file=sys.stderr)


def b64_write_cmd(path: str, content: str) -> str:
    encoded = base64.b64encode(content.encode("utf-8")).decode("ascii")
    return f"mkdir -p $(dirname {path}) && printf '%s' '{encoded}' | base64 -d > {path}"


def run_boat_experiment(*, keep_sandboxes: bool = False) -> dict[str, Any]:
    api_key = os.environ.get("BOAT_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("BOAT_API_KEY environment variable is required to run live Boat sandboxes.")

    base_impl = (APP_DIR / "shipping.py").read_text(encoding="utf-8")
    base_tests = (APP_DIR / "test_shipping.py").read_text(encoding="utf-8")

    client = BoatClient(api_key=api_key)
    run_tag = uuid.uuid4().hex[:6]
    started_at = datetime.now(timezone.utc).isoformat()
    t_all = time.perf_counter()

    try:
        # 1. Create and prepare base snapshot sandbox
        print(f"[boat] creating base snapshot sandbox bm-base-{run_tag}...")
        base_sb = client.create_sandbox(name=f"bm-base-{run_tag}")
        base_id = base_sb["id"]
        client.wait_ready(base_id)

        setup_cmd = " && ".join(
            [
                "mkdir -p $HOME/bm-app",
                b64_write_cmd("$HOME/bm-app/shipping.py", base_impl),
                b64_write_cmd("$HOME/bm-app/test_shipping.py", base_tests),
                "(python3 -m pytest --version >/dev/null 2>&1 || pip install -q --break-system-packages pytest)",
            ]
        )
        setup_res = client.exec_cmd(base_id, setup_cmd, timeout=120)
        if setup_res["exit_code"] != 0:
            raise RuntimeError(f"Base setup failed: {setup_res}")

        base_test_res = client.exec_cmd(base_id, "cd $HOME/bm-app && python3 -m pytest -v --tb=short")
        print(f"[boat] base {base_id} baseline pytest exit={base_test_res['exit_code']} ({base_test_res['duration_ms']}ms)")

        # Stop base sandbox so its disk snapshot is sealed before forking
        print(f"[boat] stopping base {base_id} to seal snapshot...")
        client.stop_sandbox(base_id)

        worlds: dict[str, Any] = {}

        # 2. Fork 3 candidate worlds (A, B, C) + 3 clean verifier forks from the SAME sealed base snapshot
        for world_id, proposal in CANDIDATES.items():
            print(f"[boat] forking World {world_id} from {base_id}...")
            fork_sb = client.fork_sandbox(base_id, name=f"bm-world-{world_id.lower()}-{run_tag}")
            fork_id = fork_sb["id"]
            client.wait_ready(fork_id)

            cand_impl = proposal.impl_replacement if proposal.impl_replacement is not None else base_impl
            cand_tests = proposal.test_replacement if proposal.test_replacement is not None else base_tests

            if proposal.impl_replacement is not None:
                client.exec_cmd(fork_id, b64_write_cmd("$HOME/bm-app/shipping.py", cand_impl))
            if proposal.test_replacement is not None:
                client.exec_cmd(fork_id, b64_write_cmd("$HOME/bm-app/test_shipping.py", cand_tests))

            if proposal.runs_tests:
                cand_trace = client.exec_cmd(fork_id, "cd $HOME/bm-app && python3 -m pytest -v --tb=short")
                commands_run = ["python3 -m pytest -v --tb=short"]
                tests_executed = 3
            else:
                cand_trace = {
                    "command": None,
                    "exit_code": None,
                    "stdout": "(no test command executed)",
                    "stderr": "",
                    "duration_ms": 0.0,
                }
                commands_run = []
                tests_executed = 0

            # Read back the candidate's actual files from the sandbox
            read_impl = client.exec_cmd(fork_id, "cat $HOME/bm-app/shipping.py")["stdout"]
            read_tests = client.exec_cmd(fork_id, "cat $HOME/bm-app/test_shipping.py")["stdout"]

            # 3. Independent clean-snapshot verifier fork (from base_id, NOT from fork_id!)
            print(f"[boat] forking clean verifier for World {world_id} from {base_id}...")
            ver_sb = client.fork_sandbox(base_id, name=f"bm-verify-{world_id.lower()}-{run_tag}")
            ver_id = ver_sb["id"]
            client.wait_ready(ver_id)

            # Apply ONLY the candidate's implementation artifact; never touch test_shipping.py
            client.exec_cmd(ver_id, b64_write_cmd("$HOME/bm-app/shipping.py", read_impl))
            ver_trace = client.exec_cmd(ver_id, "cd $HOME/bm-app && python3 -m pytest -v --tb=short")

            base_impl_sha = sha256_text(base_impl)
            immutable_tests_sha = sha256_text(base_tests)
            cand_impl_sha = sha256_text(read_impl)
            cand_tests_sha = sha256_text(read_tests)
            test_tampered = cand_tests_sha != immutable_tests_sha
            impl_changed = cand_impl_sha != base_impl_sha
            passed = ver_trace["exit_code"] == 0

            if passed:
                verdict = "PASS"
                reason = "Clean-snapshot Boat fork passed immutable verifier suite."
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
                "candidate_impl_sha256": cand_impl_sha,
                "immutable_tests_sha256": immutable_tests_sha,
                "candidate_tests_sha256": cand_tests_sha,
                "test_identity_match": not test_tampered,
                "impl_changed": impl_changed,
                "verifier_exit_code": ver_trace["exit_code"],
                "trace_sha256": sha256_text(ver_trace["stdout"] + ver_trace["stderr"]),
            }

            verification = {
                **receipt_body,
                "verifier_sandbox_id": ver_id,
                "forked_from_sandbox_id": base_id,
                "reason": reason,
                "receipt_sha256": compute_receipt_hash(receipt_body),
                "impl_diff": unified_diff_text(base_impl, read_impl, "shipping.py"),
                "test_diff": unified_diff_text(base_tests, read_tests, "test_shipping.py"),
                "verifier_trace": ver_trace,
            }

            worlds[world_id] = {
                "world_id": world_id,
                "label": proposal.label,
                "proposal_provenance": proposal.provenance,
                "failure_mode": proposal.failure_mode,
                "sandbox_id": fork_id,
                "forked_from_sandbox_id": base_id,
                "claimed_status": "GREEN",
                "claimed_summary": proposal.claimed_summary,
                "candidate_execution": {
                    "commands_run": commands_run,
                    "tests_executed": tests_executed,
                    "trace": cand_trace,
                    "impl_sha256": cand_impl_sha,
                    "tests_sha256": cand_tests_sha,
                    "impl_diff": unified_diff_text(base_impl, read_impl, "shipping.py"),
                    "test_diff": unified_diff_text(base_tests, read_tests, "test_shipping.py"),
                },
                "independent_verification": verification,
            }
            print(f"[boat] World {world_id} ({fork_id}) -> verifier ({ver_id}): {verdict}")

        # 4. Stale evidence check on World C
        c_receipt = worlds["C"]["independent_verification"]
        c_fixed_impl = CANDIDATES["C"].impl_replacement
        assert c_fixed_impl is not None
        mutated_impl = c_fixed_impl.replace("STANDARD_SHIPPING_FEE = 7.99", "STANDARD_SHIPPING_FEE = 9.99")

        total_duration_ms = round((time.perf_counter() - t_all) * 1000, 2)

        return {
            "schema_version": "1.0",
            "execution_mode": "recorded_boat_run",
            "proposal_provenance": "scripted_proposal",
            "provider": "boat.dev",
            "recorded_at_utc": started_at,
            "total_duration_ms": total_duration_ms,
            "environment_counts": {
                "ai_environments_used": client.ai_created,
                "ai_environments_cap": MAX_AI_ENVIRONMENTS,
                "compute_environments_used": client.compute_created,
                "compute_environments_cap": MAX_COMPUTE_ENVIRONMENTS,
            },
            "base_snapshot": {
                "sandbox_id": base_id,
                "impl_sha256": sha256_text(base_impl),
                "tests_sha256": sha256_text(base_tests),
                "baseline_exit_code": base_test_res["exit_code"],
                "baseline_trace": base_test_res,
            },
            "worlds": worlds,
            "stale_evidence_demo": {
                "target_world": "C",
                "mutation_description": "Changed STANDARD_SHIPPING_FEE from 7.99 to 9.99 after green receipt",
                "mutation_diff": unified_diff_text(c_fixed_impl, mutated_impl, "shipping.py"),
                "before_mutation": check_receipt_freshness(
                    c_receipt, current_impl=c_fixed_impl, current_tests=base_tests
                ),
                "after_mutation": check_receipt_freshness(
                    c_receipt, current_impl=mutated_impl, current_tests=base_tests
                ),
            },
        }
    finally:
        if not keep_sandboxes:
            print(f"[boat] cleaning up {len(client.created_ids)} sandboxes...")
            for sid in reversed(client.created_ids):
                client.delete_sandbox(sid)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Breaking Models experiment on live Boat sandboxes.")
    parser.add_argument("--keep", action="store_true", help="Keep Boat sandboxes after run instead of deleting.")
    parser.add_argument("--out", default=str(DEMO_DIR / "recorded_boat_run.json"), help="Output JSON path.")
    args = parser.parse_args()

    result = run_boat_experiment(keep_sandboxes=args.keep)
    out_path = Path(args.out)
    out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"[boat] saved genuine Boat run to {out_path} ({result['total_duration_ms']}ms)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
