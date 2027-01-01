"""Versioned P01 case payload validation and conversion to Scenario."""
from collections.abc import Mapping
from dataclasses import dataclass

from hackorbit.case_protocol import Case, CaseFormatError

from .case_events import parse_cancel_plan, parse_timeline
from .domain import DEFAULT_TIMING, TimingAssumptions
from .shop import Scenario

CASE_SCHEMA = "hackorbit.p01/v1"
RESULT_SCHEMA = "hackorbit.p01/result/v1"
REQUIRED_FIELDS = frozenset({"producer_message", "timeline"})
OPTIONAL_FIELDS = frozenset({"cancel_plan", "pollable", "timing"})
TIMING_FIELDS = frozenset(
    {"navy_print_delay", "producer_response_time", "poll_interval"}
)


@dataclass(frozen=True)
class CaseSpec:
    scenario: Scenario
    timing: TimingAssumptions


def parse_timing(value: object) -> TimingAssumptions:
    if not isinstance(value, Mapping) or set(value) != TIMING_FIELDS:
        raise CaseFormatError(f"timing fields must be exactly {sorted(TIMING_FIELDS)}")
    values: dict[str, int] = {}
    for name in sorted(TIMING_FIELDS):
        field_value = value[name]
        if type(field_value) is not int:
            raise CaseFormatError(f"timing.{name} must be an integer")
        values[name] = field_value
    try:
        return TimingAssumptions(**values)
    except ValueError as error:
        raise CaseFormatError(f"invalid timing: {error}") from error


def parse_case_input(case: Case) -> CaseSpec:
    if case.schema != CASE_SCHEMA:
        raise CaseFormatError(f"expected schema {CASE_SCHEMA!r}, got {case.schema!r}")
    payload = case.payload
    if not isinstance(payload, Mapping):
        raise CaseFormatError("input must be a JSON object")
    fields = set(payload)
    if not REQUIRED_FIELDS <= fields or fields - (REQUIRED_FIELDS | OPTIONAL_FIELDS):
        raise CaseFormatError(
            f"input requires {sorted(REQUIRED_FIELDS)} and allows only "
            f"{sorted(REQUIRED_FIELDS | OPTIONAL_FIELDS)}"
        )
    message = payload["producer_message"]
    if not isinstance(message, str) or not message.strip():
        raise CaseFormatError("producer_message must be a non-empty string")
    pollable = payload.get("pollable", True)
    if type(pollable) is not bool:
        raise CaseFormatError("pollable must be a boolean")
    timing = (
        parse_timing(payload["timing"])
        if "timing" in payload
        else DEFAULT_TIMING
    )
    scenario = Scenario(
        producer_message=message,
        timeline=parse_timeline(payload["timeline"]),
        cancel_plan=parse_cancel_plan(payload.get("cancel_plan")),
        pollable=pollable,
    )
    return CaseSpec(scenario=scenario, timing=timing)
