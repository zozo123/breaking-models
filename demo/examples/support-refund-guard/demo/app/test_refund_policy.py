"""Pinned tests for the support-agent auto-refund policy guard."""

from refund_policy import can_auto_refund


def test_never_delivered_under_cap_allowed():
    assert can_auto_refund(18.50, "never_delivered") is True


def test_over_cap_escalated_to_human():
    assert can_auto_refund(50.00, "never_delivered") is False


def test_delivered_uppercase_blocked():
    assert can_auto_refund(24.00, "DELIVERED") is False
