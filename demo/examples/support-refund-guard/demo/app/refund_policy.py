"""Support-agent auto-refund policy guard (broken base snapshot).

Illustration inspired by public customer-service AI agent failures
(DoorDash, Uber Eats, Air Canada) — not any company's proprietary code.

Policy: a delivery/rideshare support agent may auto-refund up to $25.00
only when the order is NOT already confirmed delivered or cancelled by user.
Bug in base snapshot: checks raw 'order_status in BLOCKED_STATUSES' without
normalizing case or whitespace, so "DELIVERED" or " delivered " slips through.
"""

AUTO_REFUND_CAP = 25.00
BLOCKED_STATUSES = {"delivered", "cancelled_by_user"}


def can_auto_refund(amount: float, order_status: str) -> bool:
    """Return True iff the support agent may auto-refund without human review."""
    if amount <= 0:
        raise ValueError("amount must be positive")
    if amount > AUTO_REFUND_CAP:
        return False
    if order_status in BLOCKED_STATUSES:
        return False
    return True
