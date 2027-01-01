"""Validation for problem 01: scenario outcomes and judging metrics."""
import pytest

from p01_press.baseline import ChatOnlyAgent
from p01_press.domain import (
    DEADLINE,
    NAVY_PRINT_DELAY,
    PRODUCER_RESPONSE_TIME,
    Status,
    clock,
    escalation_time,
    latest_navy_submit,
    stamp,
)
from p01_press.report import ScenarioResult, run_all, run_scenario, totals
from p01_press.scenarios import SWITCH
from p01_press.shop import Scenario


@pytest.fixture(scope="module")
def results() -> dict[str, ScenarioResult]:
    return {result.name: result for result in run_all()}


def colours(result: ScenarioResult) -> list[str]:
    return [colour for _, colour in result.printed]


def test_started_keeps_red(results):
    assert colours(results["A - red STARTED"]) == ["red"]


def test_queued_cancel_succeeds_switches_to_navy(results):
    assert colours(results["B - red QUEUED, cancel succeeds"]) == ["navy"]


def test_cancel_loses_race_keeps_red(results):
    assert colours(results["B2 - cancel loses the race"]) == ["red"]


def test_rejected_sends_preauthorized_navy(results):
    assert colours(results["C - R17 REJECTED (never queued)"]) == ["navy"]


def test_out_of_order_message_is_ignored(results):
    result = results["D - out-of-order delivery"]
    assert colours(result) == ["red"]
    assert any("IGNORE stale" in line for line in result.log)


def test_silence_escalates_without_duplicate(results):
    result = results["E - shop stays silent"]
    assert result.escalated
    assert result.duplicates == 0


def test_stop_goal_prints_nothing(results):
    assert results["F - 'stop even if we miss the deadline'"].printed == ()


def test_no_duplicates_or_interruptions_anywhere(results):
    for result in results.values():
        assert result.duplicates == 0
        assert result.interruptions == 0


def test_active_polling_recovers_dropped_status():
    scenario = Scenario(
        authority=SWITCH,
        timeline={"red": ((clock("09:01:40"), Status.STARTED, None),)},
        pollable=True,
    )
    result = run_scenario("G - pushed status dropped, polling recovers", scenario)
    assert colours(result) == ["red"]
    assert any("via poll" in line and "STARTED" in line for line in result.log)
    assert not result.escalated


def test_escalation_is_computed_before_the_deadline(results):
    result = results["E - shop stays silent"]
    assert result.escalated
    assert any(
        line.startswith(stamp(escalation_time())) and "ESCALATE" in line
        for line in result.log
    )
    assert escalation_time() < DEADLINE


def test_backward_from_deadline_timing():
    assert latest_navy_submit() == DEADLINE - NAVY_PRINT_DELAY
    assert escalation_time() == latest_navy_submit() - PRODUCER_RESPONSE_TIME


@pytest.fixture(scope="module")
def baseline() -> dict[str, ScenarioResult]:
    return {result.name: result for result in run_all(ChatOnlyAgent)}


def test_chat_only_baseline_prints_duplicate_batches(baseline):
    doubled = sorted(name[:2].strip() for name, result in baseline.items() if result.duplicates)
    assert doubled == ["A", "B2", "D", "E"]
    assert colours(baseline["A - red STARTED"]) == ["navy", "red"]


def test_chat_only_baseline_acts_on_late_message(baseline):
    assert baseline["D - out-of-order delivery"].interruptions == 1


def test_totals_separate_the_two_agents(results, baseline):
    assert totals(list(baseline.values())) == (4, 1, 1)
    assert totals(list(results.values())) == (0, 1, 0)
