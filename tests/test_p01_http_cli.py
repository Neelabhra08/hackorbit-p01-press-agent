"""Keyless CLI wiring tests for the optional P01 HTTP interpreter."""
import json
from pathlib import Path
from typing import Any

import pytest

from hackorbit.http_json_model import HttpJsonModel
from p01_press.case_input import CASE_SCHEMA
from p01_press.cli import main
from p01_press.interpretation import SWITCH_CONDITION
from p01_press.messages import SWITCH_MESSAGE


class FakeModel:
    def __init__(self) -> None:
        self.prompt = ""

    def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        self.prompt = user_prompt
        return {"goal": "navy", "max_runs": 1, "condition": SWITCH_CONDITION}


def test_http_flag_injects_structured_interpreter(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    model = FakeModel()
    monkeypatch.setattr(
        HttpJsonModel, "from_environment", classmethod(lambda cls: model)
    )
    path = tmp_path / "case.json"
    path.write_text(json.dumps({
        "schema": CASE_SCHEMA,
        "case_id": "http-case",
        "input": {
            "producer_message": SWITCH_MESSAGE,
            "timeline": {
                "red": [{
                    "event_time": "09:01:10",
                    "status": "REJECTED",
                    "delivered_at": "09:01:11",
                }]
            },
            "pollable": False,
        },
    }), encoding="utf-8")
    assert main(["--input", str(path), "--http-model"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "ok"
    assert result["answer"]["interpreter"] == "json-model-v1"
    assert result["answer"]["authority"]["goal"] == "navy"
    assert json.loads(model.prompt)["producer_message"] == SWITCH_MESSAGE


def test_http_flag_requires_case_input() -> None:
    with pytest.raises(SystemExit) as caught:
        main(["--http-model"])
    assert caught.value.code == 2
