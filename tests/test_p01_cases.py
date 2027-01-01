"""Versioned P01 JSON cases, structured timelines, and explicit input errors."""
import json
from typing import Any

from p01_press.case_input import CASE_SCHEMA, RESULT_SCHEMA
from p01_press.cases import run_case_text
from p01_press.interpretation import SWITCH_CONDITION
from p01_press.messages import SWITCH_MESSAGE


def envelope(payload: dict[str, Any], case_id: str = "case-1") -> str:
    return json.dumps({"schema": CASE_SCHEMA, "case_id": case_id, "input": payload})


def valid_payload() -> dict[str, Any]:
    return {
        "producer_message": SWITCH_MESSAGE,
        "timeline": {
            "red": [
                {
                    "event_time": "09:01:12",
                    "status": "QUEUED",
                    "delivered_at": "09:01:13",
                }
            ]
        },
        "cancel_plan": {
            "event_time": "09:02:00",
            "status": "CANCELLED",
            "delivered_at": "09:02:01",
        },
        "pollable": True,
    }


def test_structured_case_executes_with_exact_result() -> None:
    result = run_case_text(envelope(valid_payload(), "cancel-case"))
    assert result.schema == RESULT_SCHEMA
    assert result.case_id == "cancel-case"
    assert result.status == "ok"
    assert result.answer == {
        "printed": [{"event_time": "09:02:15", "colour": "navy"}],
        "duplicates": 0,
        "missed": 0,
        "interruptions": 0,
        "escalated": False,
        "authority": {
            "goal": "navy",
            "max_runs": 1,
            "condition": SWITCH_CONDITION,
        },
        "interpretation_status": "ok",
        "interpreter": "deterministic offline statement adapter (not an LLM)",
        "history_mode": "read-only",
    }
    assert result.errors == ()
    assert len(result.evidence) == 1
    assert any("status CANCELLED" in line for line in result.evidence[0]["log"])


def test_new_structured_out_of_order_timeline_preserves_event_time_policy() -> None:
    payload = {
        "producer_message": SWITCH_MESSAGE,
        "timeline": {
            "red": [
                {
                    "event_time": "09:01:40",
                    "status": "STARTED",
                    "delivered_at": "09:01:41",
                },
                {
                    "event_time": "09:01:12",
                    "status": "QUEUED",
                    "delivered_at": "09:02:30",
                },
            ]
        },
        "pollable": False,
    }
    result = run_case_text(envelope(payload, "timeline-case"))
    assert result.status == "ok"
    assert result.answer["printed"] == [
        {"event_time": "09:01:40", "colour": "red"}
    ]
    assert result.answer["duplicates"] == 0
    assert result.answer["interruptions"] == 0
    assert any("IGNORE stale QUEUED" in line for line in result.evidence[0]["log"])


def test_malformed_json_returns_exact_invalid_result() -> None:
    result = run_case_text("{")
    assert result.to_dict() == {
        "schema": RESULT_SCHEMA,
        "case_id": "unknown",
        "status": "invalid_input",
        "answer": {},
        "evidence": [],
        "errors": ["invalid JSON: Expecting property name enclosed in double quotes"],
    }


def test_unsupported_offline_language_fails_explicitly() -> None:
    payload = valid_payload()
    payload["producer_message"] = "Improvise whatever seems best."
    result = run_case_text(envelope(payload, "unsupported"))
    assert result.status == "invalid_input"
    assert result.case_id == "unsupported"
    assert result.answer == {}
    assert result.errors == (
        "unsupported producer_message for deterministic offline adapter (not an LLM); "
        "inject a JsonModel interpreter or use a known statement",
    )


def test_invalid_structured_status_is_an_input_error() -> None:
    payload = valid_payload()
    payload["timeline"]["red"][0]["status"] = "started"
    result = run_case_text(envelope(payload, "bad-status"))
    assert result.status == "invalid_input"
    assert result.case_id == "bad-status"
    assert result.errors == ("timeline.red[0].status is not a valid Status name",)
