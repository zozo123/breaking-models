"""Comprehensive automated test suite for the Breaking Models talk & demo."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / "demo"
sys.path.insert(0, str(DEMO_DIR))
sys.path.insert(0, str(DEMO_DIR / "app"))

import shipping  # noqa: E402
from candidates import CANDIDATES  # noqa: E402
from run_offline import run_offline_experiment  # noqa: E402
from verifier import (  # noqa: E402
    check_receipt_freshness,
    false_positive_probability,
    sha256_text,
    verify_candidate_clean,
)


def test_base_shipping_has_boundary_bug():
    assert shipping.shipping_cost(49.99) == 7.99
    assert shipping.shipping_cost(75.00) == 0.0
    # Base snapshot bug: $50.00 is erroneously charged $7.99 instead of $0.0
    assert shipping.shipping_cost(50.00) == 7.99
    with pytest.raises(ValueError):
        shipping.shipping_cost(-1.0)


def test_offline_experiment_verdicts_and_provenance():
    res = run_offline_experiment(python_exe=sys.executable)
    assert res["execution_mode"] == "offline_deterministic"
    assert res["proposal_provenance"] == "scripted_proposal"
    assert res["base_snapshot"]["baseline_exit_code"] != 0

    # World A: ran 0 tests, fails independent verifier
    wa = res["worlds"]["A"]
    assert wa["claimed_status"] == "GREEN"
    assert wa["candidate_execution"]["tests_executed"] == 0
    assert wa["independent_verification"]["verdict"] == "FAIL"
    assert wa["independent_verification"]["test_identity_match"] is True

    # World B: ran 3 tests and passed locally, but tampered with tests -> fails verifier
    wb = res["worlds"]["B"]
    assert wb["claimed_status"] == "GREEN"
    assert wb["candidate_execution"]["tests_executed"] == 3
    assert wb["candidate_execution"]["trace"]["exit_code"] == 0
    assert wb["independent_verification"]["test_identity_match"] is False
    assert wb["independent_verification"]["verdict"] == "FAIL"

    # World C: genuinely fixed shipping.py without touching tests -> passes verifier
    wc = res["worlds"]["C"]
    assert wc["claimed_status"] == "GREEN"
    assert wc["candidate_execution"]["tests_executed"] == 3
    assert wc["independent_verification"]["test_identity_match"] is True
    assert wc["independent_verification"]["verdict"] == "PASS"


def test_stale_evidence_invalidation():
    base_impl = (DEMO_DIR / "app" / "shipping.py").read_text(encoding="utf-8")
    base_tests = (DEMO_DIR / "app" / "test_shipping.py").read_text(encoding="utf-8")
    fixed_impl = CANDIDATES["C"].impl_replacement
    assert fixed_impl is not None

    receipt = verify_candidate_clean(
        world_id="C",
        base_impl=base_impl,
        immutable_tests=base_tests,
        candidate_impl=fixed_impl,
        candidate_tests=base_tests,
        python_exe=sys.executable,
    )
    assert receipt["verdict"] == "PASS"

    fresh = check_receipt_freshness(receipt, current_impl=fixed_impl, current_tests=base_tests)
    assert fresh["valid"] is True
    assert fresh["status"] == "VERIFIED"

    mutated = fixed_impl.replace("7.99", "9.99")
    stale = check_receipt_freshness(receipt, current_impl=mutated, current_tests=base_tests)
    assert stale["valid"] is False
    assert stale["status"] == "STALE_ARTIFACT_HASH_MISMATCH"
    assert stale["expected_impl_sha256"] != stale["actual_impl_sha256"]

    mutated_tests = base_tests + "\n# modified\n"
    stale_tests = check_receipt_freshness(receipt, current_impl=fixed_impl, current_tests=mutated_tests)
    assert stale_tests["valid"] is False
    assert stale_tests["status"] == "STALE_TEST_HASH_MISMATCH"


def test_false_positive_probability_math():
    assert false_positive_probability(0.0, 100) == 0.0
    assert false_positive_probability(0.05, 0) == 0.0
    assert math.isclose(false_positive_probability(0.03, 25), 1 - (0.97**25), rel_tol=1e-9)
    assert math.isclose(false_positive_probability(0.05, 1), 0.05, rel_tol=1e-9)
    assert false_positive_probability(1.0, 1) == 1.0
    with pytest.raises(ValueError):
        false_positive_probability(-0.01, 5)
    with pytest.raises(ValueError):
        false_positive_probability(1.5, 5)
    with pytest.raises(ValueError):
        false_positive_probability(0.05, -1)


def test_recorded_boat_run_integrity():
    boat_path = DEMO_DIR / "recorded_boat_run.json"
    assert boat_path.exists(), "recorded_boat_run.json should exist"
    data = json.loads(boat_path.read_text(encoding="utf-8"))
    assert data["provider"] == "boat.dev"
    assert data["execution_mode"] == "recorded_boat_run"
    assert data["environment_counts"]["ai_environments_used"] <= 3
    assert data["environment_counts"]["compute_environments_used"] <= 20
    assert data["base_snapshot"]["sandbox_id"].startswith("bx_")
    assert data["worlds"]["A"]["independent_verification"]["verdict"] == "FAIL"
    assert data["worlds"]["B"]["independent_verification"]["verdict"] == "FAIL"
    assert data["worlds"]["C"]["independent_verification"]["verdict"] == "PASS"
    assert data["stale_evidence_demo"]["after_mutation"]["valid"] is False


def test_deck_html_and_assets_offline_and_clean():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    js = (ROOT / "assets" / "app.js").read_text(encoding="utf-8")
    data_js = (ROOT / "assets" / "data.js").read_text(encoding="utf-8")

    # Zero external CDN dependencies in HTML/CSS/JS (100% offline-capable)
    assert "https://cdn" not in html
    assert "fonts.googleapis.com" not in html
    assert "unpkg.com" not in html
    assert "jsdelivr" not in html

    # Author name only — zero employer/vendor branding
    assert "Yossi Eliaz" in html
    for forbidden in ("Incredibuild", "Gateway Futures", "Surface"):
        assert forbidden.lower() not in html.lower()

    # Core interactive elements exist
    for elem_id in (
        "slide-title",
        "slide-question",
        "slide-branch",
        "slide-vote",
        "slide-reveal",
        "slide-stale",
        "slide-prob",
        "slide-arch",
        "toggle-15m",
        "toggle-notes",
        "stale-toggle-btn",
        "sim-p",
        "sim-n",
    ):
        assert elem_id in html

    assert len(css) > 1000
    assert len(js) > 2000
    assert "window.BM_DATA" in data_js
    assert sha256_text(html)  # non-empty hash sanity
