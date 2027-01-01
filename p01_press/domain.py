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
    REJECTED = 5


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


@dataclass(frozen=True)
class HistoryEntry:
    ref: str
    colour: str
    key: str
    status: Status
    event_time: int


@dataclass(frozen=True)
class OrderHistory:
    entries: tuple[HistoryEntry, ...]


class StatusListener(Protocol):
    def on_status(self, event_time: int, status: Status, key: str, delivered_at: int) -> None: ...

    def on_ack(self, event_time: int, key: str, delivered_at: int) -> None: ...


def clock(value: str) -> int:
    """Convert 'HH:MM:SS' to seconds since 09:00:00."""
    hours, minutes, seconds = map(int, value.split(":"))
    return (hours - 9) * 3600 + minutes * 60 + seconds


def stamp(seconds: int) -> str:
    shifted = seconds + 9 * 3600
    return f"{shifted // 3600:02d}:{shifted % 3600 // 60:02d}:{seconds % 60:02d}"


DEADLINE = clock("09:03:00")
INSTRUCTION_TIME = clock("09:01:18")


@dataclass(frozen=True)
class TimingAssumptions:
    """Illustrative simulation choices; the statement supplies only the queue close."""

    navy_print_delay: int = 14
    producer_response_time: int = 30
    poll_interval: int = 10

    def __post_init__(self) -> None:
        if self.navy_print_delay <= 0:
            raise ValueError("navy print delay must be positive")
        if self.producer_response_time < 0:
            raise ValueError("producer response time cannot be negative")
        if self.poll_interval <= 0:
            raise ValueError("poll interval must be positive")
        latest = DEADLINE - self.navy_print_delay
        escalation = latest - self.producer_response_time
        if latest < 0:
            raise ValueError("print delay leaves no submission window")
        if escalation < INSTRUCTION_TIME:
            raise ValueError("timing leaves no post-instruction escalation window")


DEFAULT_TIMING = TimingAssumptions()


def latest_navy_submit(timing: TimingAssumptions = DEFAULT_TIMING) -> int:
    """Last integer-second submit whose assumed print start is at or before DEADLINE."""
    return DEADLINE - timing.navy_print_delay


def escalation_time(timing: TimingAssumptions = DEFAULT_TIMING) -> int:
    """Latest escalation leaving the assumed producer-response and print windows."""
    return latest_navy_submit(timing) - timing.producer_response_time
