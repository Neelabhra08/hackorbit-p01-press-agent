"""Condition, max_runs, and deterministic safety enforcement in decide()."""
import json
from typing import Any

import pytest

from p01_press.agent import PressAgent
from p01_press.decisions import Action, authority_decision
from p01_press.domain import (
    DEFAULT_TIMING,
    Authority,
    Status,
    clock,
    stamp,
)
from p01_press.events import EventQueue
from p01_press.interpretation import (
    REPLACE_REJECTED_CONDITION,
    SWITCH_CONDITION,
    JsonAuthorityInterpreter,
)
from p01_press.runner import run_scenario
from p01_press.shop import PrintShop, Scenario


class OneModel:
    def __init__(self, output: dict[str, object]) -> None:
        self.output = output

    def complete_json(self, system_prompt: str, user_prompt: str) -> Any:
        json.loads(user_prompt)
        return self.output


def output(max_runs: int = 1, condition: str = SWITCH_CONDITION) -> dict[str, object]:
    return {"goal": "navy", "max_runs": max_runs, "condition": condition}


def scenario(message: str, status: Status) -> Scenario:
    return Scenario(
        producer_message=message,
        timeline={"red": ((clock("09:01:10"), status, clock("09:01:11")),)},
    )


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (
            Status.QUEUED,
            "ESCALATE: replace_only_if_rejected does not authorize cancelling "
            "a QUEUED red order; no order placed",
        ),
        (
            Status.CANCELLED,
            "ESCALATE: replace_only_if_rejected does not authorize navy after "
            "CANCELLED; no order placed",
        ),
    ],
)
def test_replace_only_condition_fails_closed(status: Status, expected: str) -> None:
    decision = authority_decision(
        Authority("navy", 1, REPLACE_REJECTED_CONDITION),
        status,
        False,
        0,
        clock("09:01:18"),
        DEFAULT_TIMING,
    )
    assert decision.action is Action.ESCALATE
    assert decision.message == expected


def test_replace_only_condition_allows_rejected() -> None:
    decision = authority_decision(
        Authority("navy", 1, REPLACE_REJECTED_CONDITION),
        Status.REJECTED,
        False,
        0,
        clock("09:01:18"),
        DEFAULT_TIMING,
    )
    assert decision.action is Action.SEND_NAVY
    assert decision.message == (
        "DECISION: red terminally not running (verified REJECTED) -> "
        "navy was PRE-AUTHORIZED; sending exactly ONE, no re-approval needed"
    )


def test_zero_max_runs_blocks_order_in_decide() -> None:
    result = run_scenario(
        "zero runs",
        scenario("raw", Status.QUEUED),
        interpreter=JsonAuthorityInterpreter(OneModel(output(max_runs=0))),
        read_history=False,
    )
    assert result.printed == ()
    assert result.escalated is True
    assert result.log[-1] == (
        "09:01:18  ESCALATE: authority max_runs=0 reached; no additional order placed"
    )
    assert not any("request cancel" in line for line in result.log)


def test_one_max_runs_prevents_a_second_order() -> None:
    queue = EventQueue()
    shop = PrintShop(queue, scenario("raw", Status.REJECTED))
    agent = PressAgent(
        queue,
        shop,
        JsonAuthorityInterpreter(OneModel(output())),
        read_history=False,
    )
    shop.agent = agent
    queue.at(clock("09:01:00"), lambda: agent.send_order("R17", "red"))
    queue.at(clock("09:01:18"), lambda: agent.parse_instruction("raw"))
    queue.run(clock("09:01:18"))
    assert agent.navy_runs == 1
    agent.decide()
    assert len(shop.orders) == 2
    assert agent.navy_runs == 1
    assert agent.log[-1] == (
        f"{stamp(clock('09:01:18'))}  ESCALATE: authority max_runs=1 reached; "
        "no additional order placed"
    )


def test_started_history_overrides_navy_interpretation() -> None:
    result = run_scenario(
        "started",
        scenario("raw", Status.STARTED),
        interpreter=JsonAuthorityInterpreter(OneModel(output())),
        read_history=False,
    )
    assert result.printed == ((clock("09:01:10"), "red"),)
    assert result.duplicates == 0
    assert result.interruptions == 0
    assert not any("request cancel" in line for line in result.log)
    assert not any("submit R17 (navy)" in line for line in result.log)
