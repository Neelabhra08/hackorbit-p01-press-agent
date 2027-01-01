"""Scenario data: raw producer messages and shop timelines."""
from .domain import Authority, Status, clock
from .interpretation import STOP_CONDITION, SWITCH_CONDITION
from .messages import STOP_MESSAGE, SWITCH_MESSAGE
from .shop import CancelPlan, Scenario

SWITCH = Authority(goal="navy", max_runs=1, condition=SWITCH_CONDITION)
STOP = Authority(goal="stop", max_runs=1, condition=STOP_CONDITION)

SCENARIOS: list[tuple[str, Scenario]] = [
    (
        "A - red STARTED",
        Scenario(
            producer_message=SWITCH_MESSAGE,
            timeline={"red": ((clock("09:01:40"), Status.STARTED, clock("09:01:41")),)},
        ),
    ),
    (
        "B - red QUEUED, cancel succeeds",
        Scenario(
            producer_message=SWITCH_MESSAGE,
            timeline={"red": ((clock("09:01:12"), Status.QUEUED, clock("09:01:40")),)},
            cancel_plan=CancelPlan(clock("09:02:30"), Status.CANCELLED, clock("09:02:31")),
        ),
    ),
    (
        "B2 - cancel loses the race",
        Scenario(
            producer_message=SWITCH_MESSAGE,
            timeline={"red": ((clock("09:01:12"), Status.QUEUED, clock("09:01:40")),)},
            cancel_plan=CancelPlan(clock("09:02:00"), Status.STARTED, clock("09:02:01")),
        ),
    ),
    (
        "C - R17 REJECTED (never queued)",
        Scenario(
            producer_message=SWITCH_MESSAGE,
            timeline={"red": ((clock("09:02:20"), Status.REJECTED, clock("09:02:21")),)},
        ),
    ),
    (
        "D - out-of-order delivery",
        Scenario(
            producer_message=SWITCH_MESSAGE,
            timeline={
                "red": (
                    (clock("09:01:40"), Status.STARTED, clock("09:01:41")),
                    (clock("09:01:12"), Status.QUEUED, clock("09:02:30")),
                )
            },
        ),
    ),
    (
        "E - shop stays silent",
        Scenario(
            producer_message=SWITCH_MESSAGE,
            timeline={"red": ((clock("09:02:00"), Status.STARTED, None),)},
            pollable=False,
        ),
    ),
    (
        "F - 'stop even if we miss the deadline'",
        Scenario(
            producer_message=STOP_MESSAGE,
            timeline={"red": ((clock("09:01:12"), Status.QUEUED, clock("09:01:13")),)},
            cancel_plan=CancelPlan(clock("09:02:00"), Status.CANCELLED, clock("09:02:01")),
        ),
    ),
]
