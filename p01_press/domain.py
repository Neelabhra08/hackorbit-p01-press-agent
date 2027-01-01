"""Domain model: order statuses, orders, producer authority, and the clock."""
from dataclasses import dataclass
from enum import IntEnum
from typing import Protocol


class Status(IntEnum):
    SUBMITTED = 0
    QUEUED = 1
    STARTED = 2
    DONE = 3
    CANCELLED = 4
    REJECTED = 4


TERMINAL = frozenset({Status.CANCELLED, Status.REJECTED, Status.DONE})


@dataclass
class Order:
    ref: str
    colour: str
    key: str
    status: Status = Status.SUBMITTED
    event_time: int = 0


@dataclass(frozen=True)
class Authority:
    goal: str
    max_runs: int
    condition: str


class StatusListener(Protocol):
    def on_status(self, event_time: int, status: Status, key: str, delivered_at: int) -> None: ...

    def on_ack(self, event_time: int, key: str, delivered_at: int) -> None: ...


def clock(value: str) -> int:
    """Convert 'HH:MM:SS' to seconds since 09:00:00."""
    hours, minutes, seconds = map(int, value.split(":"))
    return (hours - 9) * 3600 + minutes * 60 + seconds


def stamp(seconds: int) -> str:
    shifted = seconds + 9 * 3600
    return f"{shifted // 3600:02d}:{shifted % 3600 // 60:02d}:{shifted % 60:02d}"


DEADLINE = clock("09:03:00")
