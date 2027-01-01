"""Scenario runner and metrics report for problem 01."""
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .agent import PressAgent
from .domain import (
    DEADLINE,
    NAVY_PRINT_DELAY,
    POLL_INTERVAL,
    PRODUCER_RESPONSE_TIME,
    clock,
    escalation_time,
    latest_navy_submit,
    stamp,
)
from .events import EventQueue
from .scenarios import SCENARIOS
from .shop import PrintShop, Scenario

if TYPE_CHECKING:
    from .baseline import ChatOnlyAgent


@dataclass(frozen=True)
class ScenarioResult:
    name: str
    log: tuple[str, ...]
    printed: tuple[tuple[int, str], ...]
    duplicates: int
    missed: int
    interruptions: int
    escalated: bool


def run_scenario(
    name: str,
    scenario: Scenario,
    agent_cls: type[PressAgent] | type[ChatOnlyAgent] = PressAgent,
) -> ScenarioResult:
    queue = EventQueue()
    shop = PrintShop(queue, scenario)
    agent = agent_cls(queue, shop)
    shop.agent = agent
    queue.at(clock("09:01:00"), lambda: agent.send_order("R17", "red"))
    queue.at(clock("09:01:16"), agent.on_timeout)
    queue.at(clock("09:01:18"), lambda: agent.parse_instruction(scenario.authority))
    poll = getattr(agent, "poll", None)
    if poll is not None:
        for tick in range(clock("09:01:16"), DEADLINE + 1, POLL_INTERVAL):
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
    )


def run_all(agent_cls: type[PressAgent] | type[ChatOnlyAgent] = PressAgent) -> list[ScenarioResult]:
    return [run_scenario(name, scenario, agent_cls) for name, scenario in SCENARIOS]


def totals(results: list[ScenarioResult]) -> tuple[int, int, int]:
    return (
        sum(result.duplicates for result in results),
        sum(result.missed for result in results),
        sum(result.interruptions for result in results),
    )


def main() -> None:
    print(f"Computed timing: latest navy submit {stamp(latest_navy_submit())}, "
          f"escalate by {stamp(escalation_time())} "
          f"(print lead {NAVY_PRINT_DELAY}s + producer response {PRODUCER_RESPONSE_TIME}s)\n")
    results = run_all()
    for result in results:
        print("=" * 78)
        print(f"SCENARIO {result.name}")
        print("-" * 78)
        for line in result.log:
            print("  " + line)
        printed = ", ".join(f"{colour}@{stamp(e)}" for e, colour in result.printed) or "none"
        print(f"  -> batches actually printed: {printed}")
    print("=" * 78)
    print("METRICS (judging criteria: duplicates / missed / interruptions)")
    header = (
        f"{'Scenario':40} {'Printed':10} {'Dup':>4} "
        f"{'Missed':>7} {'Interr.':>8} {'Escalated':>10}"
    )
    print(header)
    print("-" * len(header))
    for result in results:
        printed = ",".join(colour for _, colour in result.printed) or "-"
        missed = str(result.missed) + ("*" if result.name.startswith("F") else "")
        print(
            f"{result.name:40} {printed:10} {result.duplicates:>4} "
            f"{missed:>7} {result.interruptions:>8} {str(result.escalated):>10}"
        )


if __name__ == "__main__":
    main()
