"""Boundary tests for zero authority and unsupported offline language."""
import pytest

from p01_press import messages
from p01_press.decisions import Action, authority_decision
from p01_press.domain import DEFAULT_TIMING, Authority, Status, clock
from p01_press.interpretation import SWITCH_CONDITION
from p01_press.offline import OfflineAuthorityInterpreter
from p01_press.runner import run_scenario
from p01_press.shop import Scenario


@pytest.mark.parametrize("status", [Status.STARTED, Status.DONE])
def test_zero_navy_authority_still_keeps_a_started_red_run(status: Status) -> None:
    decision = authority_decision(
        Authority("navy", 0, SWITCH_CONDITION),
        status,
        False,
        0,
        clock("09:01:18"),
        DEFAULT_TIMING,
    )
    assert decision.action is Action.LOG
    assert decision.message == messages.KEEP_RED


def test_running_agent_escalates_instead_of_raising_offline_language_error() -> None:
    scenario = Scenario(
        producer_message="Improvise whatever seems best.",
        timeline={
            "red": ((clock("09:01:10"), Status.REJECTED, clock("09:01:11")),)
        },
    )
    result = run_scenario(
        "unsupported offline language",
        scenario,
        interpreter=OfflineAuthorityInterpreter(),
        read_history=False,
    )
    assert result.printed == ()
    assert result.authority is None
    assert result.escalated is True
    assert result.interpretation_error is not None
    assert "unsupported producer_message" in result.interpretation_error
    assert "no cancel or new order placed" in result.log[-1]
