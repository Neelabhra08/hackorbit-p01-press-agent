"""Scenario runner and metrics report for problem 01."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .agent import PressAgent
from .domain import (
    DEADLINE,
    DEFAULT_TIMING,
    TimingAssumptions,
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
    timing: TimingAssumptions = DEFAULT_TIMING,
) -> ScenarioResult:
    queue = EventQueue()
    shop = PrintShop(queue, scenario, timing)
    agent = agent_cls(queue, shop)
    shop.agent = agent
    queue.at(clock("09:01:00"), lambda: agent.send_order("R17", "red"))
    queue.at(clock("09:01:16"), agent.on_timeout)
    queue.at(clock("09:01:18"), lambda: agent.parse_instruction(scenario.authority))
    poll = getattr(agent, "poll", None)
    if poll is not None:
        poll_ticks = set(
            range(clock("09:01:16"), DEADLINE + 1, timing.poll_interval)
        )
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
    )


def run_all(
    agent_cls: type[PressAgent] | type[ChatOnlyAgent] = PressAgent,
    timing: TimingAssumptions = DEFAULT_TIMING,
) -> list[ScenarioResult]:
    return [
        run_scenario(name, scenario, agent_cls, timing) for name, scenario in SCENARIOS
    ]


def totals(results: list[ScenarioResult]) -> tuple[int, int, int]:
    return (
        sum(result.duplicates for result in results),
        sum(result.missed for result in results),
        sum(result.interruptions for result in results),
    )


def main() -> None:
    timing = DEFAULT_TIMING
    print("TIMING ASSUMPTIONS (simulation choices, not statement-supplied facts)")
    print(
        f"  print lead={timing.navy_print_delay}s; producer response="
        f"{timing.producer_response_time}s; poll interval={timing.poll_interval}s"
    )
    print(
        "  New orders at/after 09:03:00 are rejected; a print start exactly at "
        "09:03:00 counts as on-time."
    )
    print(
        f"Computed timing: latest navy submit {stamp(latest_navy_submit(timing))}, "
        f"escalate by {stamp(escalation_time(timing))}\n"
    )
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
