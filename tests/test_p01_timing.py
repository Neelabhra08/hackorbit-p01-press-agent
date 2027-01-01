"""Deadline boundaries and timing-assumption sensitivity validation."""
import pytest

from p01_press.domain import (
    DEADLINE,
    DEFAULT_TIMING,
    Status,
    TimingAssumptions,
    clock,
    escalation_time,
    latest_navy_submit,
    stamp,
)
from p01_press.report import ScenarioResult, run_scenario
from p01_press.scenarios import SWITCH
from p01_press.shop import Scenario


def rejected_at(when: int) -> Scenario:
    return Scenario(
        authority=SWITCH,
        timeline={"red": ((when, Status.REJECTED, when),)},
    )


def test_backward_from_deadline_timing() -> None:
    assert latest_navy_submit() == DEADLINE - DEFAULT_TIMING.navy_print_delay
    assert escalation_time() == (
        latest_navy_submit() - DEFAULT_TIMING.producer_response_time
    )


@pytest.mark.parametrize(
    ("submit_at", "expected_printed", "expected_error"),
    [
        (clock("09:02:46"), ((DEADLINE, "navy"),), None),
        (clock("09:02:47"), (), "navy submission window closed"),
        (DEADLINE, (), "queue closed"),
    ],
)
def test_navy_submission_deadline_boundaries(
    submit_at: int,
    expected_printed: tuple[tuple[int, str], ...],
    expected_error: str | None,
) -> None:
    result = run_scenario(f"boundary {submit_at}", rejected_at(submit_at))
    assert result.printed == expected_printed
    if expected_error is None:
        assert result.printed[0][0] == DEADLINE
    else:
        assert any(expected_error in line for line in result.log)


def test_timing_assumptions_are_explicit_and_configurable() -> None:
    custom = TimingAssumptions(
        navy_print_delay=20,
        producer_response_time=45,
        poll_interval=7,
    )
    assert latest_navy_submit(custom) == clock("09:02:40")
    assert escalation_time(custom) == clock("09:01:55")
    assert DEFAULT_TIMING == TimingAssumptions(14, 30, 10)


def test_infeasible_timing_assumptions_are_rejected() -> None:
    with pytest.raises(ValueError, match="print delay must be positive"):
        TimingAssumptions(navy_print_delay=0)
    with pytest.raises(ValueError, match="poll interval must be positive"):
        TimingAssumptions(poll_interval=0)
    with pytest.raises(ValueError, match="no post-instruction escalation window"):
        TimingAssumptions(producer_response_time=180)


def test_print_delay_sensitivity_changes_the_actual_start() -> None:
    scenario = rejected_at(clock("09:02:20"))
    default = run_scenario("default print lead", scenario)
    slower = run_scenario(
        "twenty second print lead",
        scenario,
        timing=TimingAssumptions(navy_print_delay=20),
    )
    assert default.printed == ((clock("09:02:34"), "navy"),)
    assert slower.printed == ((clock("09:02:40"), "navy"),)


def started_poll_line(result: ScenarioResult) -> str:
    return next(
        line for line in result.log if "via poll" in line and "STARTED" in line
    )


def test_poll_interval_sensitivity_measures_status_detection_delay() -> None:
    scenario = Scenario(
        authority=SWITCH,
        timeline={"red": ((clock("09:02:00"), Status.STARTED, None),)},
        pollable=True,
    )
    default = run_scenario("ten second polls", scenario)
    custom = run_scenario(
        "seven second polls",
        scenario,
        timing=TimingAssumptions(poll_interval=7),
    )
    assert started_poll_line(default).startswith(stamp(clock("09:02:06")))
    assert started_poll_line(custom).startswith(stamp(clock("09:02:05")))
    assert not default.escalated
    assert not custom.escalated


def test_deadline_aligned_poll_prevents_late_escalation() -> None:
    scenario = Scenario(
        authority=SWITCH,
        timeline={"red": ((clock("09:02:00"), Status.STARTED, None),)},
        pollable=False,
    )
    timing = TimingAssumptions(poll_interval=7)
    result = run_scenario("aligned escalation poll", scenario, timing=timing)
    target = stamp(escalation_time(timing))
    assert result.escalated
    assert any(line.startswith(target) and "ESCALATE" in line for line in result.log)
    assert not any(
        line.startswith(stamp(clock("09:02:19"))) and "ESCALATE" in line
        for line in result.log
    )
