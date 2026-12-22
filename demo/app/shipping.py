"""Shipping cost calculator (broken base snapshot).

Requirement: orders of $50.00 or more qualify for free shipping.
Bug in base snapshot: uses strict '>' instead of '>=', charging $7.99 at $50.00.
"""

FREE_SHIPPING_THRESHOLD = 50.00
STANDARD_SHIPPING_FEE = 7.99


def shipping_cost(subtotal: float) -> float:
    """Return shipping cost in USD for a given cart subtotal."""
    if subtotal < 0:
        raise ValueError("subtotal must be non-negative")
    if subtotal > FREE_SHIPPING_THRESHOLD:
        return 0.0
    return STANDARD_SHIPPING_FEE
