"""Submission windows derived from the queue close and explicit timing assumptions."""
from .domain import DEADLINE, TimingAssumptions, latest_navy_submit, stamp


def submission_error(
    colour: str, now: int, timing: TimingAssumptions
) -> str | None:
    if now >= DEADLINE:
        return f"queue closed at {stamp(DEADLINE)}; no new orders"
    if colour == "navy":
        latest = latest_navy_submit(timing)
        if now > latest:
            return (
                f"navy submission window closed; last useful submit {stamp(latest)} "
                "under the assumed print lead"
            )
    return None
