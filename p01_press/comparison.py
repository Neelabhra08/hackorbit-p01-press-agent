"""Controlled chat-only versus read-only-history interpretation comparison."""
from dataclasses import dataclass

from .agent import PressAgent
from .domain import DEFAULT_TIMING, OrderHistory, TimingAssumptions
from .interpretation import AuthorityCandidate, AuthorityInterpreter
from .runner import ScenarioResult, run_scenario, totals
from .shop import Scenario


class HistorySpy:
    """Record the exact history argument crossing each interpreter boundary."""

    def __init__(self, delegate: AuthorityInterpreter) -> None:
        self.delegate = delegate
        self.received: list[OrderHistory | None] = []

    def interpret(
        self,
        producer_message: str,
        history: OrderHistory | None = None,
    ) -> AuthorityCandidate:
        self.received.append(history)
        return self.delegate.interpret(producer_message, history)


@dataclass(frozen=True)
class ComparisonResult:
    name: str
    chat_only: ScenarioResult
    chat_with_history: ScenarioResult
    chat_only_metrics: tuple[int, int, int]
    history_metrics: tuple[int, int, int]
    chat_only_history_calls: tuple[OrderHistory | None, ...]
    history_calls: tuple[OrderHistory | None, ...]


def compare_interpretations(
    name: str,
    scenario: Scenario,
    chat_only_interpreter: AuthorityInterpreter,
    history_interpreter: AuthorityInterpreter,
    timing: TimingAssumptions = DEFAULT_TIMING,
) -> ComparisonResult:
    chat_spy = HistorySpy(chat_only_interpreter)
    history_spy = HistorySpy(history_interpreter)
    chat_only = run_scenario(
        name,
        scenario,
        PressAgent,
        timing,
        interpreter=chat_spy,
        read_history=False,
    )
    with_history = run_scenario(
        name,
        scenario,
        PressAgent,
        timing,
        interpreter=history_spy,
        read_history=True,
    )
    return ComparisonResult(
        name=name,
        chat_only=chat_only,
        chat_with_history=with_history,
        chat_only_metrics=totals([chat_only]),
        history_metrics=totals([with_history]),
        chat_only_history_calls=tuple(chat_spy.received),
        history_calls=tuple(history_spy.received),
    )
