"""Strict JSON conversion for structured print-shop timeline events."""
import re
from collections.abc import Mapping

from hackorbit.case_protocol import CaseFormatError

from .domain import Status, clock
from .shop import CancelPlan

EVENT_FIELDS = frozenset({"event_time", "status", "delivered_at"})
INITIAL_SUBMIT = clock("09:01:00")
TIME_PATTERN = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d")


def timestamp(value: object, field: str) -> int:
    if not isinstance(value, str) or TIME_PATTERN.fullmatch(value) is None:
        raise CaseFormatError(f"{field} must be an HH:MM:SS string")
    result = clock(value)
    if result < INITIAL_SUBMIT:
        raise CaseFormatError(f"{field} must be at or after 09:01:00")
    return result


def parse_event(value: object, label: str) -> tuple[int, Status, int | None]:
    if not isinstance(value, Mapping):
        raise CaseFormatError(f"{label} must be a JSON object")
    if set(value) != EVENT_FIELDS:
        raise CaseFormatError(f"{label} fields must be exactly {sorted(EVENT_FIELDS)}")
    event_time = timestamp(value["event_time"], f"{label}.event_time")
    status_value = value["status"]
    if not isinstance(status_value, str) or status_value not in Status.__members__:
        raise CaseFormatError(f"{label}.status is not a valid Status name")
    delivered_value = value["delivered_at"]
    delivered_at = (
        None
        if delivered_value is None
        else timestamp(delivered_value, f"{label}.delivered_at")
    )
    if delivered_at is not None and delivered_at < event_time:
        raise CaseFormatError(f"{label}.delivered_at cannot precede event_time")
    return event_time, Status[status_value], delivered_at


def parse_timeline(value: object) -> dict[str, tuple[tuple[int, Status, int | None], ...]]:
    if not isinstance(value, Mapping):
        raise CaseFormatError("timeline must be a JSON object keyed by colour")
    unknown = set(value) - {"red"}
    if unknown:
        raise CaseFormatError(f"unsupported timeline colours: {sorted(unknown)}")
    raw_events = value.get("red", [])
    if not isinstance(raw_events, list):
        raise CaseFormatError("timeline.red must be a JSON array")
    events = tuple(
        parse_event(event, f"timeline.red[{index}]")
        for index, event in enumerate(raw_events)
    )
    return {"red": events} if "red" in value else {}


def parse_cancel_plan(value: object) -> CancelPlan | None:
    if value is None:
        return None
    return CancelPlan(*parse_event(value, "cancel_plan"))
