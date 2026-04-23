"""
Lightweight event classifier — decides wake_now vs queue.
Rule-based by default. No LLM call needed here.
"""

WAKE_IMMEDIATELY = {
    "payment_failed",
    "refund_requested",
    "customer_message_received",
    "shipment_delayed",
    "no_update_for_n_hours",
    "instruction_added",
}

TERMINAL_EVENTS = {
    "delivered",
    "order_cancelled",
    "refund_completed",
}

QUEUE_FOR_LATER = {
    "order_created",
    "payment_confirmed",
    "shipment_created",
}


def classify_event(event: dict, aggressiveness: str = "normal", wake_guidance: str = "") -> bool:
    """
    Returns True if the agent should wake immediately.
    Returns False if the event can wait until next scheduled check.
    """
    event_type = event.get("type", "")

    # Terminal events don't need agent wake (workflow handles termination)
    if event_type in TERMINAL_EVENTS:
        return False

    # Always wake for critical events
    if event_type in WAKE_IMMEDIATELY:
        return True

    # Aggressiveness modifiers
    if aggressiveness == "aggressive":
        # Wake for almost everything
        return event_type not in QUEUE_FOR_LATER

    if aggressiveness == "conservative":
        # Only wake for truly critical events
        return event_type in {"payment_failed", "refund_requested", "customer_message_received"}

    # Default: normal — only wake for known important events
    return event_type in WAKE_IMMEDIATELY
