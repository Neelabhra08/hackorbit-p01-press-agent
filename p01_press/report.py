"""Default scenario report; execution lives in runner.py."""
from .domain import DEFAULT_TIMING, escalation_time, latest_navy_submit, stamp
from .runner import ScenarioResult, run_all, run_scenario, totals

__all__ = ["ScenarioResult", "run_all", "run_scenario", "totals", "main"]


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
