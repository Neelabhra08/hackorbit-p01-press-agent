"""Operator-facing press-desk messages separated from state transitions."""

KEEP_RED = (
    "DECISION: KEEP RED - condition 'if red has started, keep it' overrides "
    "the navy preference; no cancel, no new order"
)
OUTCOME_UNKNOWN = (
    "DECISION: outcome UNKNOWN -> active polling; "
    "never a blind re-order, never a promise"
)
GOAL_STOP = (
    "DECISION: goal is STOP - no navy authorized; missing the deadline is intended"
)
TIMEOUT = (
    "TIMEOUT after R17 (connection dropped) -> INQUIRY, "
    "not a resubmit (idempotency key preserved)"
)


def navy_authorized(status_name: str) -> str:
    return (
        f"DECISION: red terminally not running (verified {status_name}) -> "
        "navy was PRE-AUTHORIZED; sending exactly ONE, no re-approval needed"
    )
