"""Pure authority decisions; deterministic status and safety checks are final."""
from dataclasses import dataclass
from enum import Enum

from . import messages
from .domain import Authority, Status, TimingAssumptions
from .interpretation import REPLACE_REJECTED_CONDITION
from .policy import submission_error


class Action(Enum):
    LOG = 0
    CANCEL_RED = 1
    SEND_NAVY = 2
    ESCALATE = 3


@dataclass(frozen=True)
class Decision:
    action: Action
    message: str


def authority_decision(
    authority: Authority | None,
    status: Status | None,
    cancel_requested: bool,
    navy_runs: int,
    now: int,
    timing: TimingAssumptions,
) -> Decision:
    if authority is None:
        name = status.name if status else "UNKNOWN"
        return Decision(
            Action.LOG,
            f"original goal stands (one red batch); status={name}; no action",
        )
    if status in (Status.STARTED, Status.DONE):
        return Decision(Action.LOG, messages.KEEP_RED)
    if authority.goal == "navy" and navy_runs >= authority.max_runs:
        return Decision(
            Action.ESCALATE,
            f"ESCALATE: authority max_runs={authority.max_runs} reached; "
            "no additional order placed",
        )
    if status is Status.QUEUED:
        if authority.condition == REPLACE_REJECTED_CONDITION:
            return Decision(
                Action.ESCALATE,
                "ESCALATE: replace_only_if_rejected does not authorize cancelling "
                "a QUEUED red order; no order placed",
            )
        if cancel_requested:
            return Decision(Action.LOG, "DECISION: cancel already requested; WAIT")
        return Decision(
            Action.CANCEL_RED,
            "DECISION: red QUEUED -> request cancel, then WAIT for the final status",
        )
    if status not in (Status.CANCELLED, Status.REJECTED):
        if status is None:
            return Decision(Action.LOG, messages.OUTCOME_UNKNOWN)
        return Decision(
            Action.LOG,
            f"DECISION: status {status.name} -> WAIT; no new order",
        )
    if authority.goal == "stop":
        return Decision(Action.LOG, messages.GOAL_STOP)
    if status is Status.CANCELLED and authority.condition == REPLACE_REJECTED_CONDITION:
        return Decision(
            Action.ESCALATE,
            "ESCALATE: replace_only_if_rejected does not authorize navy after "
            "CANCELLED; no order placed",
        )
    error = submission_error("navy", now, timing)
    if error is not None:
        return Decision(Action.LOG, error)
    message = messages.navy_authorized(
        status.name,
        run=navy_runs + 1,
        max_runs=authority.max_runs,
    )
    return Decision(Action.SEND_NAVY, message)
