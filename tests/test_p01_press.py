"""Validation for problem 01: scenario outcomes and judging metrics."""
import pytest

from p01_press.report import ScenarioResult, run_all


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
