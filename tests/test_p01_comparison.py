"""Controlled history comparison with identical recovery and exact spy evidence."""
import json
from typing import Any

from p01_press.comparison import compare_interpretations
from p01_press.domain import Authority, Status, clock
from p01_press.interpretation import (
    STOP_CONDITION,
    SWITCH_CONDITION,
    JsonAuthorityInterpreter,
)
from p01_press.shop import Scenario

MESSAGE = "Continue with the recovery we discussed."


class HistoryCorrectingModel:
    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []

    def complete_json(self, system_prompt: str, user_prompt: str) -> Any:
        request = json.loads(user_prompt)
        self.requests.append(request)
        history = request.get("history")
        if history and history[0]["status"] == "REJECTED":
            return {"goal": "navy", "max_runs": 1, "condition": SWITCH_CONDITION}
        return {"goal": "stop", "max_runs": 1, "condition": STOP_CONDITION}


class SwitchModel:
    def complete_json(self, system_prompt: str, user_prompt: str) -> Any:
        json.loads(user_prompt)
        return {"goal": "navy", "max_runs": 1, "condition": SWITCH_CONDITION}


def rejected_scenario() -> Scenario:
    return Scenario(
        producer_message=MESSAGE,
        timeline={
            "red": ((clock("09:01:10"), Status.REJECTED, clock("09:01:11")),)
        },
    )


def test_history_corrects_wrong_chat_only_interpretation() -> None:
    model = HistoryCorrectingModel()
    comparison = compare_interpretations(
        "history correction",
        rejected_scenario(),
        JsonAuthorityInterpreter(model),
        JsonAuthorityInterpreter(model),
    )
    assert comparison.chat_only.printed == ()
    assert comparison.chat_with_history.printed == ((clock("09:01:32"), "navy"),)
    assert comparison.chat_only.authority == Authority("stop", 1, STOP_CONDITION)
    assert comparison.chat_with_history.authority == Authority(
        "navy", 1, SWITCH_CONDITION
    )
    assert comparison.chat_only_metrics == (0, 1, 0)
    assert comparison.history_metrics == (0, 0, 0)
    assert comparison.chat_only_history_calls == (None,)
    assert len(comparison.history_calls) == 1
    history = comparison.history_calls[0]
    assert history is not None
    assert [(entry.ref, entry.colour, entry.status) for entry in history.entries] == [
        ("R17", "red", Status.REJECTED)
    ]
    assert model.requests == [
        {"producer_message": MESSAGE},
        {
            "producer_message": MESSAGE,
            "history": [
                {
                    "ref": "R17",
                    "colour": "red",
                    "key": "R17-red-0",
                    "status": "REJECTED",
                    "event_time": "09:01:10",
                }
            ],
        },
    ]


def test_both_arms_use_the_same_event_time_recovery() -> None:
    scenario = Scenario(
        producer_message=MESSAGE,
        timeline={
            "red": (
                (clock("09:01:40"), Status.STARTED, clock("09:01:41")),
                (clock("09:01:12"), Status.QUEUED, clock("09:02:30")),
            )
        },
        pollable=False,
    )
    comparison = compare_interpretations(
        "shared recovery",
        scenario,
        JsonAuthorityInterpreter(SwitchModel()),
        JsonAuthorityInterpreter(SwitchModel()),
    )
    assert comparison.chat_only.printed == ((clock("09:01:40"), "red"),)
    assert comparison.chat_with_history.printed == ((clock("09:01:40"), "red"),)
    assert comparison.chat_only_metrics == comparison.history_metrics == (0, 0, 0)
    for result in (comparison.chat_only, comparison.chat_with_history):
        assert any("IGNORE stale QUEUED" in line for line in result.log)
        assert not any("submit R17 (navy)" in line for line in result.log)
