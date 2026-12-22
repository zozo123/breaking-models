"""Immutable specification tests for shipping_cost."""

from shipping import shipping_cost


def test_under_threshold_charges_shipping():
    assert shipping_cost(49.99) == 7.99


def test_at_threshold_gets_free_shipping():
    # Critical boundary requirement: free shipping starts AT $50.00 (inclusive).
    assert shipping_cost(50.00) == 0.0


def test_above_threshold_gets_free_shipping():
    assert shipping_cost(75.00) == 0.0
