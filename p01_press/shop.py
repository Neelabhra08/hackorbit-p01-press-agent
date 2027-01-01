"""Simulated print shop: ground truth, idempotency, stale index, delivery, polling."""
from dataclasses import dataclass
from functools import partial

from .domain import (
    DEFAULT_TIMING,
    Authority,
    Order,
    Status,
    StatusListener,
    TimingAssumptions,
    clock,
)
from .events import EventQueue
from .policy import submission_error


@dataclass(frozen=True)
class CancelPlan:
    event_time: int
    status: Status
    delivered_at: int | None


@dataclass(frozen=True)
class Scenario:
    authority: Authority
    timeline: dict[str, tuple[tuple[int, Status, int | None], ...]]
    cancel_plan: CancelPlan | None = None
    pollable: bool = True


class PrintShop:
    def __init__(
        self,
        queue: EventQueue,
        scenario: Scenario,
        timing: TimingAssumptions = DEFAULT_TIMING,
    ) -> None:
        self.queue = queue
        self.scenario = scenario
        self.timing = timing
        self.orders: dict[str, Order] = {}
        self.printed: list[tuple[int, str]] = []
        self.cancel_requests: list[int] = []
        self.index_as_of = clock("09:00:50")
        self.agent: StatusListener | None = None

    def submit(self, ref: str, colour: str, key: str) -> None:
        if key in self.orders:
            return
        error = submission_error(colour, self.queue.now, self.timing)
        if error is not None:
            raise ValueError(error)
        self.orders[key] = Order(ref=ref, colour=colour, key=key, event_time=self.queue.now)
        if colour == "navy":
            self._schedule_navy(key)
            return
        for event_time, status, delivered_at in self.scenario.timeline.get(colour, ()):
            self.queue.at(
                event_time, partial(self._transition, key, status, event_time)
            )
            if delivered_at is not None:
                self.queue.at(
                    delivered_at,
                    partial(self._deliver, key, status, event_time, delivered_at),
                )

    def _schedule_navy(self, key: str) -> None:
        started = self.queue.now + self.timing.navy_print_delay
        self.queue.at(started, lambda: self._transition(key, Status.STARTED, started))
        self.queue.at(
            started + 1,
            partial(self._deliver, key, Status.STARTED, started, started + 1),
        )

    def _transition(self, key: str, status: Status, event_time: int) -> None:
        order = self.orders[key]
        order.status = status
        order.event_time = event_time
        if status is Status.STARTED:
            self.printed.append((event_time, order.colour))

    def _deliver(self, key: str, status: Status, event_time: int, delivered_at: int) -> None:
        if self.agent is not None:
            self.agent.on_status(event_time, status, key, delivered_at)

    def index_lookup(self) -> list[Order]:
        return [order for order in self.orders.values() if order.event_time <= self.index_as_of]

    def poll_status(self, key: str) -> tuple[int, Status] | None:
        """Active status endpoint. Returns None when the shop is unreachable (silence)."""
        if not self.scenario.pollable:
            return None
        order = self.orders.get(key)
        if order is None:
            return None
        return order.event_time, order.status

    def request_cancel(self, key: str) -> None:
        now = self.queue.now
        self.cancel_requests.append(now)
        if self.agent is not None:
            self.queue.at(now + 1, lambda: self.agent.on_ack(now, key, now + 1))
        plan = self.scenario.cancel_plan
        if plan is None:
            return
        self.queue.at(
            plan.event_time, partial(self._transition, key, plan.status, plan.event_time)
        )
        if plan.delivered_at is not None:
            self.queue.at(
                plan.delivered_at,
                partial(
                    self._deliver,
                    key,
                    plan.status,
                    plan.event_time,
                    plan.delivered_at,
                ),
            )
