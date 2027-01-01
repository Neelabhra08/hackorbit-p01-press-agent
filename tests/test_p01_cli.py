"""P01 CLI case input and preservation of the default report."""
import json
from pathlib import Path

import pytest

from p01_press.case_input import CASE_SCHEMA, RESULT_SCHEMA
from p01_press.cli import main
from p01_press.messages import SWITCH_MESSAGE


def test_input_cli_executes_versioned_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "case.json"
    path.write_text(
        json.dumps(
            {
                "schema": CASE_SCHEMA,
                "case_id": "cli-case",
                "input": {
                    "producer_message": SWITCH_MESSAGE,
                    "timeline": {
                        "red": [
                            {
                                "event_time": "09:01:10",
                                "status": "REJECTED",
                                "delivered_at": "09:01:11",
                            }
                        ]
                    },
                    "pollable": False,
                },
            }
        ),
        encoding="utf-8",
    )
    assert main(["--input", str(path)]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    result = json.loads(captured.out)
    assert result["schema"] == RESULT_SCHEMA
    assert result["case_id"] == "cli-case"
    assert result["status"] == "ok"
    assert result["answer"]["printed"] == [
        {"event_time": "09:01:32", "colour": "navy"}
    ]


def test_input_cli_reports_malformed_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{", encoding="utf-8")
    assert main(["--input", str(path)]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["schema"] == RESULT_SCHEMA
    assert result["case_id"] == "unknown"
    assert result["status"] == "invalid_input"
    assert result["errors"] == [
        "invalid JSON: Expecting property name enclosed in double quotes"
    ]


def test_no_input_preserves_default_report(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    output = capsys.readouterr().out
    assert output.splitlines()[0] == (
        "INTERPRETER: deterministic offline statement adapter (not an LLM)"
    )
    assert output.count("SCENARIO ") == 7
    assert output.count("-> batches actually printed:") == 7
    assert "METRICS (judging criteria: duplicates / missed / interruptions)" in output
