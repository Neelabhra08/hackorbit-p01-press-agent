"""Raw producer interpretation, strict validation, and fail-closed behavior."""
import json
from typing import Any

import pytest

from p01_press.domain import Authority, Status, clock
from p01_press.interpretation import (
    STOP_CONDITION,
    SWITCH_CONDITION,
    AuthorityError,
    JsonAuthorityInterpreter,
    validate_authority,
)
from p01_press.messages import STOP_MESSAGE, SWITCH_MESSAGE
from p01_press.runner import run_scenario
from p01_press.shop import Scenario


def candidate(
    goal: object = "navy",
    max_runs: object = 1,
    condition: object = SWITCH_CONDITION,
) -> dict[str, object]:
    return {"goal": goal, "max_runs": max_runs, "condition": condition}


class ScriptedModel:
    def __init__(self, *outputs: object) -> None:
        self.outputs = list(outputs)
        self.requests: list[dict[str, Any]] = []

    def complete_json(self, system_prompt: str, user_prompt: str) -> Any:
        self.requests.append(json.loads(user_prompt))
        output = self.outputs.pop(0)
        if isinstance(output, Exception):
            raise output
        return output


def rejected_scenario(message: str) -> Scenario:
    return Scenario(
        producer_message=message,
        timeline={
            "red": ((clock("09:01:10"), Status.REJECTED, clock("09:01:11")),)
        },
    )


@pytest.mark.parametrize(
    ("message", "output", "expected_authority", "expected_printed"),
    [
        (
            SWITCH_MESSAGE,
            candidate(),
            Authority("navy", 1, SWITCH_CONDITION),
            ((clock("09:01:32"), "navy"),),
        ),
        (
            STOP_MESSAGE,
            candidate("stop", 1, STOP_CONDITION),
            Authority("stop", 1, STOP_CONDITION),
            (),
        ),
        (
            "Use one navy batch only if red has not started.",
            candidate(
                condition=(
                    "switch if red can still be stopped or never ran; keep red if started"
                )
            ),
            Authority("navy", 1, SWITCH_CONDITION),
            ((clock("09:01:32"), "navy"),),
        ),
        (
            "Cancel red and accept missing the cutoff; no navy.",
            candidate("stop", 1, "stop even if we miss the deadline"),
            Authority("stop", 1, STOP_CONDITION),
            (),
        ),
    ],
)
def test_raw_messages_reach_decide_through_fake_model(
    message: str,
    output: dict[str, object],
    expected_authority: Authority,
    expected_printed: tuple[tuple[int, str], ...],
) -> None:
    model = ScriptedModel(output)
    result = run_scenario(
        "raw message",
        rejected_scenario(message),
        interpreter=JsonAuthorityInterpreter(model),
        read_history=False,
    )
    assert result.authority == expected_authority
    assert result.printed == expected_printed
    assert model.requests == [{"producer_message": message}]


@pytest.mark.parametrize(
    ("output", "expected_error"),
    [
        (candidate(max_runs=True), "authority max_runs must be an integer from 0 to 4"),
        (candidate(max_runs=5), "authority max_runs must be an integer from 0 to 4"),
        (
            candidate(condition=STOP_CONDITION),
            "unsupported authority goal/condition combination",
        ),
        (
            {**candidate(), "extra": True},
            "authority fields must be exactly ['condition', 'goal', 'max_runs']",
        ),
        (
            {"goal": "navy", "max_runs": 1},
            "authority fields must be exactly ['condition', 'goal', 'max_runs']",
        ),
    ],
)
def test_invalid_candidates_are_rejected_exactly(
    output: dict[str, object], expected_error: str
) -> None:
    with pytest.raises(AuthorityError) as caught:
        validate_authority(output)
    assert str(caught.value) == expected_error


def test_ambiguous_output_escalates_without_ordering() -> None:
    output = {"goal": "navy", "max_runs": 1}
    result = run_scenario(
        "ambiguous",
        rejected_scenario("unclear instruction"),
        interpreter=JsonAuthorityInterpreter(ScriptedModel(output)),
        read_history=False,
    )
    assert result.printed == ()
    assert result.authority is None
    assert result.escalated is True
    assert result.interpretation_error == (
        "authority fields must be exactly ['condition', 'goal', 'max_runs']"
    )
    assert result.log[-1] == (
        "09:01:18  ESCALATE to producer: authority is ambiguous or invalid; "
        "no cancel or new order placed"
    )
    assert not any("submit R17 (navy)" in line for line in result.log)
