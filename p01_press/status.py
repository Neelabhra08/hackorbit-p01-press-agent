"""Monotonic event-time order history, independent of message arrival order."""
from collections.abc import Callable

from .domain import Status, stamp


class StatusTracker:
    def __init__(self, log: Callable[[str, int | None], None]) -> None:
        self.statuses: dict[str, tuple[int, Status]] = {}
        self._log = log

    def apply(
        self,
        event_time: int,
        status: Status,
        key: str,
        delivered_at: int,
        via: str,
    ) -> bool:
        current = self.statuses.get(key)
        if current and event_time <= current[0]:
            if via == "push":
                self._log(
                    f"IGNORE stale {status.name} for {key} "
                    f"(event {stamp(event_time)} <= known {stamp(current[0])})",
                    delivered_at,
                )
            return False
        if current and status < current[1]:
            self._log(
                f"IGNORE regressive {status.name} after {current[1].name}",
                delivered_at,
            )
            return False
        self.statuses[key] = (event_time, status)
        self._log(
            f"status {status.name} for {key} "
            f"(event-time {stamp(event_time)}, via {via})",
            delivered_at,
        )
        return True
