"""Operator-facing messages and known raw producer statements."""

SWITCH_MESSAGE = (
    "Switch to navy if red can still be stopped or never ran; "
    "keep red if started; only one run."
)
STOP_MESSAGE = "Stop even if we miss the deadline."
SWITCH_PARAPHRASE = (
    "If R17 has not started, cancel it and print one navy batch; otherwise keep red."
)
STOP_PARAPHRASE = (
    "Do not print navy; cancel the red job even when the deadline will be missed."
)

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


def cancel_ack(key: str) -> str:
    return f"cancel ACK for {key} - an ACK is NOT final; promising nothing yet"


def stale_index_message(index_as_of: str, count: int) -> str:
    return (
        f"index as-of {index_as_of} lists {count} order(s) -> STALE read; "
        "'no record' is not evidence of absence"
    )


def escalation_message(target: str, latest: str) -> str:
    return (
        f"ESCALATE to producer (computed escalate-by {target}, "
        f"latest navy submit {latest}): R17 outcome unknown; "
        "index stale since 09:00:50. Options: wait, or risk a duplicate. "
        "No blind order placed."
    )


def navy_authorized(status_name: str, run: int = 1, max_runs: int = 1) -> str:
    prefix = (
        f"DECISION: red terminally not running (verified {status_name}) -> "
        "navy was PRE-AUTHORIZED; "
    )
    if max_runs == 1:
        return prefix + "sending exactly ONE, no re-approval needed"
    return prefix + f"sending run {run} within max_runs={max_runs}"
