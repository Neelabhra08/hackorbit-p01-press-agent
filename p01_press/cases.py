"""Execute versioned P01 cases and serialize deterministic result envelopes."""
from pathlib import Path

from hackorbit.case_protocol import (
    Case,
    CaseFormatError,
    CaseResult,
    invalid_result,
    load_case,
    parse_case,
)

from .case_input import CASE_SCHEMA, RESULT_SCHEMA, parse_case_input
from .domain import Authority, stamp
from .interpretation import AuthorityInterpreter
from .offline import OfflineAuthorityInterpreter, UnsupportedMessageError
from .runner import ScenarioResult, run_scenario


def authority_payload(authority: Authority | None) -> dict[str, object] | None:
    if authority is None:
        return None
    return {
        "goal": authority.goal,
        "max_runs": authority.max_runs,
        "condition": authority.condition,
    }


def case_answer(
    result: ScenarioResult,
    interpreter_label: str,
    read_history: bool,
) -> dict[str, object]:
    return {
        "printed": [
            {"event_time": stamp(event_time), "colour": colour}
            for event_time, colour in result.printed
        ],
        "duplicates": result.duplicates,
        "missed": result.missed,
        "interruptions": result.interruptions,
        "escalated": result.escalated,
        "authority": authority_payload(result.authority),
        "interpretation_status": (
            "ambiguous" if result.interpretation_error is not None else "ok"
        ),
        "interpreter": interpreter_label,
        "history_mode": "read-only" if read_history else "chat-only",
    }


def run_case(
    case: Case,
    *,
    interpreter: AuthorityInterpreter | None = None,
    read_history: bool = True,
) -> CaseResult:
    try:
        spec = parse_case_input(case)
    except CaseFormatError as error:
        return invalid_result(RESULT_SCHEMA, case.case_id, error)
    selected = interpreter if interpreter is not None else OfflineAuthorityInterpreter()
    label = getattr(selected, "label", type(selected).__name__)
    try:
        result = run_scenario(
            case.case_id,
            spec.scenario,
            timing=spec.timing,
            interpreter=selected,
            read_history=read_history,
        )
    except UnsupportedMessageError as error:
        return invalid_result(RESULT_SCHEMA, case.case_id, error)
    if isinstance(selected, OfflineAuthorityInterpreter) and result.interpretation_error:
        return invalid_result(RESULT_SCHEMA, case.case_id, result.interpretation_error)
    errors = (
        (result.interpretation_error,)
        if result.interpretation_error is not None
        else ()
    )
    return CaseResult(
        schema=RESULT_SCHEMA,
        case_id=case.case_id,
        answer=case_answer(result, label, read_history),
        evidence=({"log": list(result.log)},),
        errors=errors,
    )


def run_case_text(
    text: str,
    *,
    interpreter: AuthorityInterpreter | None = None,
    read_history: bool = True,
) -> CaseResult:
    try:
        case = parse_case(text, CASE_SCHEMA)
    except CaseFormatError as error:
        return invalid_result(RESULT_SCHEMA, "unknown", error)
    return run_case(case, interpreter=interpreter, read_history=read_history)


def run_case_path(
    path: Path,
    *,
    interpreter: AuthorityInterpreter | None = None,
    read_history: bool = True,
) -> CaseResult:
    try:
        case = load_case(path, CASE_SCHEMA)
    except (CaseFormatError, OSError) as error:
        return invalid_result(RESULT_SCHEMA, "unknown", error)
    return run_case(case, interpreter=interpreter, read_history=read_history)
