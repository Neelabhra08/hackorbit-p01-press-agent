"""Discrete-event scenario execution and shared judging metrics."""
from dataclasses import dataclass

from .agent import PressAgent
from .baseline import ChatOnlyAgent
from .domain import (
    DEADLINE,
    DEFAULT_TIMING,
    Authority,
    TimingAssumptions,
    clock,
    escalation_time,
)
from .events import EventQueue
from .interpretation import AuthorityInterpreter
from .offline import statement_for_authority
from .scenarios import SCENARIOS
from .shop import PrintShop, Scenario


@dataclass(frozen=True)
class ScenarioResult:
    name: str
    log: tuple[str, ...]
    printed: tuple[tuple[int, str], ...]
    duplicates: int
    missed: int
    interruptions: int
    escalated: bool
    authority: Authority | None = None
    interpretation_error: str | None = None


def run_scenario(
    name: str,
    scenario: Scenario,
    agent_cls: type[PressAgent] | type[ChatOnlyAgent] = PressAgent,
    timing: TimingAssumptions = DEFAULT_TIMING,
    *,
    interpreter: AuthorityInterpreter | None = None,
    read_history: bool = True,
) -> ScenarioResult:
    queue = EventQueue()
    shop = PrintShop(queue, scenario, timing)
    if issubclass(agent_cls, ChatOnlyAgent):
        agent = agent_cls(queue, shop, interpreter)
    else:
        agent = agent_cls(queue, shop, interpreter, read_history)
    shop.agent = agent
    message = scenario.producer_message
    if message is None:
        if scenario.authority is None:
            raise ValueError("scenario has no producer message")
        message = statement_for_authority(scenario.authority)
    queue.at(clock("09:01:00"), lambda: agent.send_order("R17", "red"))
    queue.at(clock("09:01:16"), agent.on_timeout)
    queue.at(clock("09:01:18"), lambda: agent.parse_instruction(message))
    poll = getattr(agent, "poll", None)
    if poll is not None:
        poll_ticks = set(range(clock("09:01:16"), DEADLINE + 1, timing.poll_interval))
        poll_ticks.add(escalation_time(timing))
        for tick in sorted(poll_ticks):
            queue.at(tick, poll)
    queue.at(DEADLINE, agent.on_deadline)
    queue.run(DEADLINE)
    red_started = next((e for e, colour in shop.printed if colour == "red"), None)
    interruptions = int(
        red_started is not None
        and bool(shop.cancel_requests)
        and min(shop.cancel_requests) > red_started
    )
    return ScenarioResult(
        name=name,
        log=tuple(agent.log),
        printed=tuple(shop.printed),
        duplicates=max(0, len(shop.printed) - 1),
        missed=int(not shop.printed),
        interruptions=interruptions,
        escalated=agent.escalated,
        authority=agent.authority,
        interpretation_error=agent.interpretation_error,
    )


def run_all(
    agent_cls: type[PressAgent] | type[ChatOnlyAgent] = PressAgent,
    timing: TimingAssumptions = DEFAULT_TIMING,
    *,
    interpreter: AuthorityInterpreter | None = None,
    read_history: bool = True,
) -> list[ScenarioResult]:
    return [
        run_scenario(
            name,
            scenario,
            agent_cls,
            timing,
            interpreter=interpreter,
            read_history=read_history,
        )
        for name, scenario in SCENARIOS
    ]


def totals(results: list[ScenarioResult]) -> tuple[int, int, int]:
    return (
        sum(result.duplicates for result in results),
        sum(result.missed for result in results),
        sum(result.interruptions for result in results),
    )
