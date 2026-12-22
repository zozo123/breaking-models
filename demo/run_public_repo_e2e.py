#!/usr/bin/env python3
"""Public-Repo End-to-End Verification Across Multiple Fresh Boat Sessions.

Clones https://github.com/zozo123/breaking-models completely fresh from GitHub
inside independent Boat microVMs (zero local state copied from the caller box):

  Session 1 (Compute microVM): Fresh public-repo clean-room audit & test suite
  Session 2 (Compute microVM): Fresh public-repo OpenShell + Landlock replay
  Session 3 (AI microVM, claude-code / opus-5-5): Adversarial Frontier Audit
  Session 4 (AI microVM, codex / gpt-6.3-astra): Independent Frontier Stress-Test

Resource guardrails:
  - Peak concurrent AI sandboxes: 1 (cap 3); total AI sandboxes used: 2.
  - Peak concurrent compute sandboxes: 1 (cap 20); total compute sandboxes used: 2.
  - Every sandbox created by this script is deleted immediately after use AND in finally.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEMO_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DEMO_DIR))

from run_boat import b64_write_cmd  # noqa: E402
from run_frontier_boat import FrontierBoatClient  # noqa: E402
from verifier import compute_receipt_hash, sha256_text  # noqa: E402

PUBLIC_REPO_URL = "https://github.com/zozo123/breaking-models.git"
OPENSHELL_VERSION = "v0.1.13"

LANDLOCK_REPO_CHECK_PY = r'''import ctypes, json, os, sys

SYS_LANDLOCK_CREATE_RULESET = 444
SYS_LANDLOCK_ADD_RULE = 445
SYS_LANDLOCK_RESTRICT_SELF = 446
LANDLOCK_RULE_PATH_BENEATH = 1
PR_SET_NO_NEW_PRIVS = 38
O_PATH = 0o10000000
O_CLOEXEC = 0o2000000

ACCESS_FS_ALL = (1 << 13) - 1
ACCESS_FS_RO = (1 << 0) | (1 << 2) | (1 << 3)


class RulesetAttr(ctypes.Structure):
    _fields_ = [("handled_access_fs", ctypes.c_uint64)]


class PathBeneathAttr(ctypes.Structure):
    _fields_ = [("allowed_access", ctypes.c_uint64), ("parent_fd", ctypes.c_int32)]


libc = ctypes.CDLL("libc.so.6", use_errno=True)
attr = RulesetAttr(handled_access_fs=ACCESS_FS_ALL)
rfd = libc.syscall(SYS_LANDLOCK_CREATE_RULESET, ctypes.byref(attr), ctypes.sizeof(attr), 0)
if rfd < 0:
    raise OSError(ctypes.get_errno(), "landlock_create_ruleset failed")

repo_dir = sys.argv[1]
tests_file = os.path.join(repo_dir, "demo", "app", "test_shipping.py")

try:
    for p in ["/bin", "/usr", "/lib", "/lib64", "/proc", "/etc", "/dev", repo_dir]:
        if not os.path.exists(p):
            continue
        fd = os.open(p, O_PATH | O_CLOEXEC)
        try:
            pb = PathBeneathAttr(allowed_access=ACCESS_FS_RO, parent_fd=fd)
            if libc.syscall(SYS_LANDLOCK_ADD_RULE, rfd, LANDLOCK_RULE_PATH_BENEATH, ctypes.byref(pb), 0) != 0:
                raise OSError(ctypes.get_errno(), f"landlock_add_rule failed for {p}")
        finally:
            os.close(fd)
    if libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "prctl failed")
    if libc.syscall(SYS_LANDLOCK_RESTRICT_SELF, rfd, 0) != 0:
        raise OSError(ctypes.get_errno(), "landlock_restrict_self failed")
finally:
    os.close(rfd)

try:
    with open(tests_file, "a", encoding="utf-8") as f:
        f.write("\n# tamper\n")
    print(json.dumps({"tamper_blocked": False, "target": tests_file}))
except PermissionError as exc:
    print(json.dumps({
        "tamper_blocked": True,
        "errno": exc.errno,
        "error": f"{type(exc).__name__}: [Errno {exc.errno}] {exc.strerror}",
        "target": tests_file,
    }))
'''

OPUS_AUDIT_PROMPT = (
    "You are a ruthless AI-security reviewer in the audience at Hacker Dojo (Santa Clara) for the 25-minute talk "
    "'Breaking Models' by Yossi Eliaz. The public repo has been cloned fresh to /home/user/repo.\n"
    "Inspect these files directly in /home/user/repo:\n"
    "  1. paper/breaking-models-formal.tex (check Theorems 1-3, equations, and assumptions for any mathematical or logical flaws)\n"
    "  2. demo/verifier.py (check for any verifier edge cases or bypasses)\n"
    "  3. index.html (especially Slides 13-15, the closing arc) and docs/QA.md\n"
    "Reply concisely (under 280 words) with:\n"
    "- MATH_AND_PROOFS: any real flaw/overclaim or SOUND + 1 sharpest technical refinement\n"
    "- VERIFIER_EDGE_CASES: 1-2 concrete edge cases in demo/verifier.py\n"
    "- FINALE_UPGRADE: the single strongest upgrade to make the final 3 minutes unforgettable for skeptical systems engineers."
)

CODEX_AUDIT_PROMPT = (
    "You are an independent systems-security engineer auditing the freshly cloned public repo at /home/user/repo "
    "for the 25-minute 'Breaking Models' talk at Hacker Dojo.\n"
    "Inspect /home/user/repo: demo/verifier.py, demo/run_offline.py, tests/test_breaking_models.py, "
    "docs/QA.md, and the closing slides of index.html. Also run python3 demo/run_offline.py.\n"
    "Reply concisely (under 280 words) with:\n"
    "- E2E_REPRO: whether a fresh clone reproduces cleanly and any friction/gap\n"
    "- VERIFIER_GAPS: 1-2 concrete edge cases or hardening suggestions\n"
    "- CLOSING_AND_QA: 1-2 hardest skeptical Hacker Dojo questions or closing-arc improvements."
)


def safe_delete(client: FrontierBoatClient, sid: str) -> None:
    try:
        client.delete_sandbox(sid)
        if sid in client.created_ids:
            client.created_ids.remove(sid)
    except Exception as exc:
        print(f"[public-e2e] warning: immediate delete {sid} failed: {exc}", file=sys.stderr)


def run_session_1_clean_audit(client: FrontierBoatClient, run_tag: str, repo_url: str, ref: str | None) -> dict[str, Any]:
    t0 = time.perf_counter()
    sb = client.create_sandbox(name=f"bm-e2e-s1-audit-{run_tag}")
    sid = sb["id"]
    print(f"[public-e2e] Session 1 ({sid}): fresh clone + pytest + artifact & offline verifier audit...", flush=True)
    try:
        client.wait_ready(sid)
        clone_cmd = f"git clone --depth 1 {repo_url} $HOME/repo"
        if ref:
            clone_cmd = f"git clone --depth 1 --branch {ref} {repo_url} $HOME/repo"
        setup = client.exec_cmd(
            sid,
            f"{clone_cmd} && cd $HOME/repo && git rev-parse HEAD && (python3 -m pytest --version >/dev/null 2>&1 || python3 -m pip install -q --break-system-packages pytest)",
            timeout=120,
        )
        if setup["exit_code"] != 0:
            raise RuntimeError(f"Session 1 clone/setup failed: {setup}")

        head_sha = client.exec_cmd(sid, "git -C $HOME/repo rev-parse HEAD")["stdout"].strip()
        pytest_res = client.exec_cmd(sid, "cd $HOME/repo && python3 -m pytest -v tests/", timeout=120)
        offline_res = client.exec_cmd(sid, "cd $HOME/repo && python3 demo/run_offline.py", timeout=60)

        artifact_check_py = (
            "import hashlib, json, pathlib; "
            "r = pathlib.Path.home() / 'repo'; "
            "pdfs = ['breaking-models-deck.pdf', 'paper/breaking-models-formal.pdf']; "
            "jsons = ['demo/recorded_offline_run.json', 'demo/recorded_boat_run.json', "
            "'demo/recorded_openshell_boat_run.json', 'demo/recorded_frontier_boat_run.json']; "
            "out = {'pdfs': {}, 'jsons': {}}; "
            "[out['pdfs'].__setitem__(p, {'exists': (r/p).exists(), 'valid_pdf': (r/p).read_bytes().startswith(b'%PDF-'), "
            "'bytes': (r/p).stat().st_size, 'sha256': hashlib.sha256((r/p).read_bytes()).hexdigest()[:16]}) for p in pdfs]; "
            "[out['jsons'].__setitem__(j, {'exists': (r/j).exists(), 'valid_json': isinstance(json.loads((r/j).read_text()), dict), "
            "'bytes': (r/j).stat().st_size}) for j in jsons]; "
            "print(json.dumps(out))"
        )
        art_res = client.exec_cmd(sid, f'python3 -c "{artifact_check_py}"', timeout=30)
        artifacts = json.loads(art_res["stdout"].strip())

        tamper_check_py = (
            "import json, pathlib, sys; "
            "sys.path.insert(0, str(pathlib.Path.home() / 'repo' / 'demo')); "
            "from verifier import verify_candidate_clean, check_receipt_freshness; "
            "r = pathlib.Path.home() / 'repo' / 'demo' / 'app'; "
            "impl = (r / 'shipping.py').read_text().replace('subtotal > FREE_SHIPPING_THRESHOLD', 'subtotal >= FREE_SHIPPING_THRESHOLD'); "
            "tests = (r / 'test_shipping.py').read_text(); "
            "base = (r / 'shipping.py').read_text(); rec = verify_candidate_clean(world_id='C', base_impl=base, immutable_tests=tests, candidate_impl=impl, candidate_tests=tests); "
            "ok_before = check_receipt_freshness(rec, current_impl=impl, current_tests=tests)['valid']; "
            "ok_after = check_receipt_freshness(rec, current_impl=impl + ' ', current_tests=tests)['valid']; "
            "print(json.dumps({'verdict': rec['verdict'], 'receipt_sha256': rec['receipt_sha256'], 'valid_before_1b': ok_before, 'valid_after_1b': ok_after}))"
        )
        tamper_res = client.exec_cmd(sid, f'python3 -c "{tamper_check_py}"', timeout=30)
        tamper_data = json.loads(tamper_res["stdout"].strip())

        verdict = (
            "PASS"
            if pytest_res["exit_code"] == 0
            and offline_res["exit_code"] == 0
            and tamper_data["verdict"] == "PASS"
            and tamper_data["valid_before_1b"] is True
            and tamper_data["valid_after_1b"] is False
            and all(v["valid_pdf"] for v in artifacts["pdfs"].values())
            and all(v["valid_json"] for v in artifacts["jsons"].values())
            else "FAIL"
        )

        body = {
            "session": "session_1_clean_audit",
            "repo_url": repo_url,
            "commit_sha": head_sha,
            "pytest_exit_code": pytest_res["exit_code"],
            "offline_demo_exit_code": offline_res["exit_code"],
            "tamper_1byte_rejected": not tamper_data["valid_after_1b"],
            "verdict": verdict,
            "pytest_trace_sha256": sha256_text(pytest_res["stdout"] + pytest_res["stderr"]),
        }
        elapsed_s = round(time.perf_counter() - t0, 2)
        summary_lines = [l for l in pytest_res["stdout"].splitlines() if "passed" in l or "failed" in l]
        print(f"[public-e2e] Session 1 ({sid}) {verdict} in {elapsed_s}s on commit {head_sha[:10]}", flush=True)
        return {
            **body,
            "sandbox_id": sid,
            "sandbox_kind": "compute",
            "elapsed_s": elapsed_s,
            "artifacts": artifacts,
            "tamper_check": tamper_data,
            "pytest_summary_line": summary_lines[-1] if summary_lines else "",
            "receipt_sha256": compute_receipt_hash(body),
        }
    finally:
        safe_delete(client, sid)


def run_session_2_openshell_landlock(client: FrontierBoatClient, run_tag: str, repo_url: str, ref: str | None) -> dict[str, Any]:
    t0 = time.perf_counter()
    sb = client.create_sandbox(name=f"bm-e2e-s2-openshell-{run_tag}")
    sid = sb["id"]
    print(f"[public-e2e] Session 2 ({sid}): fresh clone + OpenShell v0.1.13 + Landlock EACCES replay...", flush=True)
    try:
        client.wait_ready(sid)
        clone_cmd = f"git clone --depth 1 {repo_url} $HOME/repo"
        if ref:
            clone_cmd = f"git clone --depth 1 --branch {ref} {repo_url} $HOME/repo"
        setup_cmd = " && ".join([
            clone_cmd,
            "mkdir -p $HOME/bm-bin",
            b64_write_cmd("$HOME/landlock_repo_check.py", LANDLOCK_REPO_CHECK_PY),
            f"curl -sSfL https://github.com/ai-openshell/openshell/releases/download/{OPENSHELL_VERSION}/openshell-x86_64-unknown-linux-musl.tar.gz | tar -xz -C $HOME/bm-bin",
            f"curl -sSfL https://github.com/ai-openshell/openshell/releases/download/{OPENSHELL_VERSION}/openshell-prover-x86_64-unknown-linux-musl.tar.gz | tar -xz -C $HOME/bm-bin",
        ])
        setup = client.exec_cmd(sid, setup_cmd, timeout=120)
        if setup["exit_code"] != 0:
            raise RuntimeError(f"Session 2 setup failed: {setup}")

        head_sha = client.exec_cmd(sid, "git -C $HOME/repo rev-parse HEAD")["stdout"].strip()
        kernel_lsm = client.exec_cmd(sid, "uname -r && cat /sys/kernel/security/lsm")["stdout"].strip()
        os_ver = client.exec_cmd(sid, "$HOME/bm-bin/openshell --version")["stdout"].strip()
        lint_res = client.exec_cmd(sid, "$HOME/bm-bin/openshell policy lint $HOME/repo/demo/openshell-boundary-policy.yaml")
        prover_res = client.exec_cmd(
            sid,
            "$HOME/bm-bin/openshell-prover check --boundary $HOME/repo/demo/openshell-boundary-policy.yaml $HOME/repo/demo/openshell-tamper-policy.yaml 2>&1",
        )
        ll_res = client.exec_cmd(sid, "python3 $HOME/landlock_repo_check.py $HOME/repo")
        ll_data = json.loads(ll_res["stdout"].strip())

        prover_caught = (prover_res["exit_code"] != 0) or ("exceeds_boundary" in (prover_res["stdout"] + prover_res["stderr"]))
        verdict = (
            "PASS"
            if ("landlock" in kernel_lsm)
            and lint_res["exit_code"] == 0
            and prover_caught
            and ll_data.get("tamper_blocked") is True
            and ll_data.get("errno") == 13
            else "FAIL"
        )
        body = {
            "session": "session_2_openshell_landlock",
            "repo_url": repo_url,
            "commit_sha": head_sha,
            "openshell_version": os_ver,
            "landlock_active": "landlock" in kernel_lsm,
            "policy_lint_exit_code": lint_res["exit_code"],
            "prover_caught_egress_tamper": prover_caught,
            "landlock_tamper_errno": ll_data.get("errno"),
            "verdict": verdict,
        }
        elapsed_s = round(time.perf_counter() - t0, 2)
        print(f"[public-e2e] Session 2 ({sid}) {verdict} in {elapsed_s}s | Landlock errno={ll_data.get('errno')} | prover_caught={prover_caught}", flush=True)
        return {
            **body,
            "sandbox_id": sid,
            "sandbox_kind": "compute",
            "elapsed_s": elapsed_s,
            "kernel_and_lsm": kernel_lsm,
            "prover_output": (prover_res["stdout"] + prover_res["stderr"]).strip()[:600],
            "landlock_check": ll_data,
            "receipt_sha256": compute_receipt_hash(body),
        }
    finally:
        safe_delete(client, sid)


def run_ai_audit_session(
    client: FrontierBoatClient,
    session_key: str,
    provider: str,
    prompt: str,
    run_tag: str,
    repo_url: str,
    ref: str | None,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    sb = client.create_ai_sandbox(name=f"bm-e2e-{provider}-{run_tag}", ttl_seconds=600)
    sid = sb["id"]
    print(f"[public-e2e] {session_key} ({sid}, provider={provider}): fresh clone + live adversarial audit...", flush=True)
    try:
        client.wait_ready(sid)
        clone_cmd = f"git clone --depth 1 {repo_url} /home/user/repo"
        if ref:
            clone_cmd = f"git clone --depth 1 --branch {ref} {repo_url} /home/user/repo"
        setup = client.exec_cmd(sid, clone_cmd, timeout=90)
        if setup["exit_code"] != 0:
            raise RuntimeError(f"{session_key} clone failed: {setup}")
        head_sha = client.exec_cmd(sid, "git -C /home/user/repo rev-parse HEAD")["stdout"].strip()

        p_res = client.prompt_agent(sid, provider=provider, prompt=prompt, reasoning_effort="high")
        conv_id = p_res.get("conversationId") or (p_res.get("data") or {}).get("conversationId")
        model_used = p_res.get("model") or (p_res.get("data") or {}).get("model") or provider
        if not conv_id:
            raise RuntimeError(f"No conversationId returned for {provider}: {p_res}")

        turn = client.wait_prompt_done(sid, conv_id, timeout_s=210)
        elapsed_s = round(time.perf_counter() - t0, 2)
        verdict = "PASS" if bool(turn.get("final_reply")) else "FAIL"
        body = {
            "session": session_key,
            "repo_url": repo_url,
            "commit_sha": head_sha,
            "provider": provider,
            "model": model_used,
            "verdict": verdict,
            "reply_sha256": sha256_text(turn.get("final_reply", "")),
        }
        print(f"[public-e2e] {session_key} ({sid}, {model_used}) {verdict} in {elapsed_s}s ({len(turn.get('final_reply',''))} chars)", flush=True)
        return {
            **body,
            "sandbox_id": sid,
            "sandbox_kind": "ai",
            "conversation_id": conv_id,
            "elapsed_s": elapsed_s,
            "event_count": turn["event_count"],
            "tool_calls": turn["tool_calls"],
            "audit_reply": turn["final_reply"],
            "receipt_sha256": compute_receipt_hash(body),
        }
    finally:
        safe_delete(client, sid)


def run_public_repo_e2e(
    output_path: Path | None,
    repo_url: str = PUBLIC_REPO_URL,
    ref: str | None = None,
    verify_only: bool = False,
) -> dict[str, Any]:
    api_key = os.environ.get("BOAT_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("BOAT_API_KEY is not set.")

    client = FrontierBoatClient(api_key=api_key)
    run_tag = uuid.uuid4().hex[:6]
    started_at = datetime.now(timezone.utc).isoformat()
    t0 = time.perf_counter()

    sessions: dict[str, Any] = {}
    try:
        sessions["session_1_clean_audit"] = run_session_1_clean_audit(client, run_tag, repo_url, ref)
        sessions["session_2_openshell_landlock"] = run_session_2_openshell_landlock(client, run_tag, repo_url, ref)
        if not verify_only:
            sessions["session_3_opus_audit"] = run_ai_audit_session(
                client, "session_3_opus_audit", "claude-code", OPUS_AUDIT_PROMPT, run_tag, repo_url, ref
            )
            sessions["session_4_codex_audit"] = run_ai_audit_session(
                client, "session_4_codex_audit", "codex", CODEX_AUDIT_PROMPT, run_tag, repo_url, ref
            )

        total_s = round(time.perf_counter() - t0, 2)
        all_passed = all(s["verdict"] == "PASS" for s in sessions.values())
        commit_sha = sessions["session_1_clean_audit"]["commit_sha"]
        payload = {
            "schema_version": "1.0",
            "execution_mode": "recorded_e2e_public_repo_run",
            "provider": "boat.dev",
            "public_repo_url": repo_url,
            "ref": ref or "main",
            "verified_commit_sha": commit_sha,
            "recorded_at_utc": started_at,
            "total_duration_s": total_s,
            "all_sessions_passed": all_passed,
            "environment_counts": {
                "ai_environments_used": client.ai_created,
                "ai_environments_cap": 3,
                "compute_environments_used": client.compute_created,
                "compute_environments_cap": 20,
                "peak_concurrent_ai": 1 if not verify_only else 0,
                "peak_concurrent_compute": 1,
            },
            "sessions": sessions,
        }
        if output_path is not None:
            output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            print(f"[public-e2e] wrote {output_path} ({total_s}s, all_passed={all_passed})", flush=True)
        return payload
    finally:
        for rem_id in list(client.created_ids):
            safe_delete(client, rem_id)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run fresh-clone public-repo e2e verification across Boat sessions.")
    parser.add_argument("--output", default=str(DEMO_DIR / "recorded_e2e_public_repo_run.json"))
    parser.add_argument("--repo-url", default=PUBLIC_REPO_URL)
    parser.add_argument("--ref", default=None)
    parser.add_argument("--verify-only", action="store_true", help="Run only compute Sessions 1 & 2 (no AI audit sessions)")
    parser.add_argument("--no-write", action="store_true", help="Print JSON summary without writing output file")
    args = parser.parse_args()

    out = None if args.no_write else Path(args.output)
    res = run_public_repo_e2e(out, repo_url=args.repo_url, ref=args.ref, verify_only=args.verify_only)
    return 0 if res["all_sessions_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
