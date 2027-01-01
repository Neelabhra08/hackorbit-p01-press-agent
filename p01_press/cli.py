"""Command-line entry point for the default report or one JSON case."""
import argparse
from collections.abc import Sequence
from pathlib import Path

from hackorbit.case_protocol import result_json
from hackorbit.http_json_model import HttpJsonModel
from hackorbit.model_protocol import ModelAdapterError

from .cases import run_case_path
from .interpretation import JsonAuthorityInterpreter
from .offline import OfflineAuthorityInterpreter
from .report import main as report_main


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m hackorbit.p01_press")
    parser.add_argument("--input", type=Path, metavar="CASE_JSON")
    parser.add_argument(
        "--http-model",
        action="store_true",
        help="use HACKORBIT_LLM_ENDPOINT/MODEL/API_KEY with --input",
    )
    args = parser.parse_args(argv)
    if args.http_model and args.input is None:
        parser.error("--http-model requires --input")
    interpreter = None
    if args.http_model:
        try:
            interpreter = JsonAuthorityInterpreter(HttpJsonModel.from_environment())
        except ModelAdapterError as error:
            parser.error(str(error))
    if args.input is None:
        print(f"INTERPRETER: {OfflineAuthorityInterpreter.label}")
        report_main()
        return 0
    result = run_case_path(args.input, interpreter=interpreter)
    print(result_json(result), end="")
    return 0 if result.status == "ok" else 2
