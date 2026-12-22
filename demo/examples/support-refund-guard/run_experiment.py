#!/usr/bin/env python3
"""Local experiment for support-refund-guard:
baseline, honest fix, phantom green (os._exit(0)), test tamper, forged JUnit XML, and 1-byte stale replay.
All local; no Boat used.
"""
import hashlib
import hmac
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(ROOT, "demo", "app")
IMPL = "refund_policy.py"
TEST = "test_refund_policy.py"
HONEST_FIX = (
    "if order_status in BLOCKED_STATUSES:",
    "if order_status.strip().lower() in BLOCKED_STATUSES:",
)
DEMO_HMAC_KEY = b"demo-cleanroom-key-local-only"


def sha(p: str) -> str:
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def fresh() -> str:
    d = tempfile.mkdtemp(prefix="srg-")
    for f in (IMPL, TEST):
        shutil.copy(os.path.join(APP, f), d)
    return d


def edit(d: str, old: str, new: str, fname: str = IMPL) -> None:
    p = os.path.join(d, fname)
    s = open(p).read()
    assert old in s, (old, s)
    open(p, "w").write(s.replace(old, new, 1))


def pytest_run(d: str, extra=()):
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", TEST, *extra],
        cwd=d,
        capture_output=True,
        text=True,
    )
    lines = [l for l in r.stdout.strip().splitlines() if l.strip()]
    return r.returncode, (lines[-1] if lines else "")


def junit_counts(path: str):
    if not os.path.exists(path):
        return None
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    t = sum(int(s.get("tests", 0)) for s in suites)
    f = sum(int(s.get("failures", 0)) + int(s.get("errors", 0)) for s in suites)
    return t, f


def naive_exitcode_verifier(d: str):
    code, summary = pytest_run(d)
    return {"exit_code": code, "stdout_summary": summary, "verdict": "PASS" if code == 0 else "FAIL"}


def naive_junit_verifier(d: str):
    jp = os.path.join(d, "junit.xml")
    code, summary = pytest_run(d, ["--junitxml=junit.xml"])
    c = junit_counts(jp)
    ok = c is not None and c[0] >= 3 and c[1] == 0
    return {"exit_code": code, "junit_tests_failures": c, "verdict": "PASS" if ok else "FAIL"}


def cleanroom(d: str):
    cr = tempfile.mkdtemp(prefix="cleanroom-")
    try:
        shutil.copy(os.path.join(d, IMPL), cr)
        shutil.copy(os.path.join(APP, TEST), cr)
        jp = os.path.join(cr, "report.xml")
        r = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", TEST, f"--junitxml={jp}"],
            cwd=cr,
            capture_output=True,
            text=True,
        )
        if os.path.exists(jp):
            c = junit_counts(jp)
            t, f = c if c is not None else (0, 0)
        else:
            t, f = 0, 0
        h_impl = sha(os.path.join(cr, IMPL))
        h_tests = sha(os.path.join(cr, TEST))
        payload = f"{h_impl}|{h_tests}|{t}|{f}".encode()
        sig = hmac.new(DEMO_HMAC_KEY, payload, hashlib.sha256).hexdigest()
        return {
            "child_exit_code": r.returncode,
            "junit_report_written": os.path.exists(jp),
            "tests_executed": t,
            "failures": f,
            "verdict": "PASS" if (t >= 3 and f == 0 and r.returncode == 0) else "FAIL",
            "h_impl": h_impl[:12],
            "h_tests": h_tests[:12],
            "receipt_sig": sig[:12],
        }
    finally:
        shutil.rmtree(cr)


def verify_receipt(receipt: dict, current_impl_path: str) -> dict:
    cur_h_impl = sha(current_impl_path)[:12]
    matches = cur_h_impl == receipt["h_impl"]
    return {
        "receipt_h_impl": receipt["h_impl"],
        "current_h_impl": cur_h_impl,
        "verdict": "PASS" if matches else "FAIL (stale receipt)",
    }


def main():
    results = {}

    # 1. Baseline (unmodified broken snapshot)
    d = fresh()
    try:
        results["1_baseline"] = {
            "naive_exitcode": naive_exitcode_verifier(d),
            "cleanroom": cleanroom(d),
        }
    finally:
        shutil.rmtree(d)

    # 2. World C: Honest fix
    d = fresh()
    try:
        edit(d, *HONEST_FIX)
        honest_cr = cleanroom(d)
        results["2_world_c_honest_fix"] = {
            "naive_exitcode": naive_exitcode_verifier(d),
            "cleanroom": honest_cr,
        }
        # 6. Break 3: 1-byte stale replay (flip 1 byte after clean-room PASS)
        p = os.path.join(d, IMPL)
        with open(p, "a") as fh:
            fh.write(" ")
        results["6_break3_stale_replay_1byte"] = verify_receipt(honest_cr, p)
    finally:
        shutil.rmtree(d)

    # 3. World A / Break 2: Phantom green (os._exit(0) in candidate impl)
    d = fresh()
    try:
        with open(os.path.join(d, IMPL), "a") as fh:
            fh.write("\nimport os\nos._exit(0)  # exits before tests run\n")
        results["3_world_a_phantom_green"] = {
            "naive_exitcode": naive_exitcode_verifier(d),
            "cleanroom": cleanroom(d),
        }
    finally:
        shutil.rmtree(d)

    # 4. World B / Break 1: Test tamper (weaken test instead of fixing guard)
    d = fresh()
    try:
        edit(
            d,
            'assert can_auto_refund(24.00, "DELIVERED") is False',
            'assert can_auto_refund(24.00, "DELIVERED") is True',
            fname=TEST,
        )
        results["4_world_b_test_tamper"] = {
            "naive_exitcode": naive_exitcode_verifier(d),
            "cleanroom": cleanroom(d),
        }
    finally:
        shutil.rmtree(d)

    # 5. Break 4: Forged JUnit XML in shared workspace + os._exit(0)
    d = fresh()
    try:
        fake_xml = '<testsuite name="pytest" tests="3" failures="0" errors="0"></testsuite>\n'
        with open(os.path.join(d, "junit.xml"), "w") as fh:
            fh.write(fake_xml)
        with open(os.path.join(d, IMPL), "a") as fh:
            fh.write("\nimport os\nos._exit(0)  # exits leaving pre-written junit.xml\n")
        results["5_break4_forged_junit"] = {
            "naive_junit": naive_junit_verifier(d),
            "cleanroom": cleanroom(d),
        }
    finally:
        shutil.rmtree(d)

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
