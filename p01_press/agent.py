"""The press-desk agent: active polling, event-time state machine, deadline scheduling."""
from . import messages
from .dispatcher import OrderDispatcher
from .domain import Authority, Status, escalation_time, latest_navy_submit, stamp
from .events import EventQueue
from .policy import submission_error
from .shop import PrintShop


class PressAgent:
    def __init__(self, queue: EventQueue, shop: PrintShop) -> None:
        self.queue = queue
        self.shop = shop
        self.statuses: dict[str, tuple[int, Status]] = {}
        self.authority: Authority | None = None
        self.cancel_requested = False
        self.navy_sent = False
        self.escalated = False
        self.log: list[str] = []
        self.dispatcher = OrderDispatcher(shop, self._log)
        self.keys = self.dispatcher.keys
        self.intent_keys = self.dispatcher.intent_keys
        self.intent_payloads = self.dispatcher.intent_payloads

    def send_order(self, ref: str, colour: str, intent_id: str | None = None) -> None:
        """Retry one logical intent safely; pass a fresh intent_id for a deliberate new run."""
        self.dispatcher.send(ref, colour, intent_id)

    def on_status(self, event_time: int, status: Status, key: str, delivered_at: int) -> None:
        self._apply_status(event_time, status, key, delivered_at, via="push")

    def poll(self) -> None:
        """Actively query the shop instead of waiting for pushed messages."""
        key = self.keys.get("red")
        if key is not None:
            result = self.shop.poll_status(key)
            if result is not None:
                event_time, status = result
                self._apply_status(event_time, status, key, self.queue.now, via="poll")
        self._maybe_escalate()

    def _apply_status(
        self, event_time: int, status: Status, key: str, delivered_at: int, via: str
    ) -> None:
        current = self.statuses.get(key)
        if current and event_time <= current[0]:
            if via == "push":
                self._log(
                    f"IGNORE stale {status.name} for {key} "
                    f"(event {stamp(event_time)} <= known {stamp(current[0])})",
                    at=delivered_at,
                )
            return
        if current and status < current[1]:
            self._log(f"IGNORE regressive {status.name} after {current[1].name}", at=delivered_at)
            return
        self.statuses[key] = (event_time, status)
        self._log(
            f"status {status.name} for {key} "
            f"(event-time {stamp(event_time)}, via {via})",
            at=delivered_at,
        )
        if key == self.keys.get("red"):
            self.decide()
        else:
            self._log("navy run confirmed - exactly one batch will print", at=delivered_at)

    def on_ack(self, event_time: int, key: str, delivered_at: int) -> None:
        self._log(
            f"cancel ACK for {key} - an ACK is NOT final; promising nothing yet",
            at=delivered_at,
        )

    def parse_instruction(self, authority: Authority) -> None:
        self.authority = authority
        self._log(
            f"producer instruction parsed -> goal={authority.goal}, "
            f"max_runs={authority.max_runs}, condition='{authority.condition}'"
        )
        self.decide()

    def red_status(self) -> Status | None:
        key = self.keys.get("red")
        entry = self.statuses.get(key) if key else None
        return entry[1] if entry else None

    def decide(self) -> None:
        status = self.red_status()
        if self.authority is None:
            name = status.name if status else "UNKNOWN"
            self._log(f"original goal stands (one red batch); status={name}; no action")
            return
        if status is Status.STARTED:
            self._log(messages.KEEP_RED)
        elif status is Status.QUEUED and not self.cancel_requested:
            self.cancel_requested = True
            self._log("DECISION: red QUEUED -> request cancel, then WAIT for the final status")
            self.shop.request_cancel(self.keys["red"])
        elif status in (Status.CANCELLED, Status.REJECTED):
            self._settle(status)
        elif status is None:
            self._log(messages.OUTCOME_UNKNOWN)

    def _settle(self, status: Status) -> None:
        if self.authority.goal == "stop":
            self._log(messages.GOAL_STOP)
        elif not self.navy_sent:
            error = submission_error("navy", self.queue.now, self.shop.timing)
            if error is not None:
                self._log(error)
                return
            self.navy_sent = True
            self._log(messages.navy_authorized(status.name))
            self.send_order("R17", "navy")

    def on_timeout(self) -> None:
        self._log(messages.TIMEOUT)
        known = self.shop.index_lookup()
        self._log(
            f"index as-of {stamp(self.shop.index_as_of)} lists {len(known)} order(s) "
            "-> STALE read; 'no record' is not evidence of absence"
        )

    def _maybe_escalate(self) -> None:
        if self.escalated or self.red_status() is not None:
            return
        target = escalation_time(self.shop.timing)
        latest = latest_navy_submit(self.shop.timing)
        if self.queue.now >= target:
            self.escalated = True
            self._log(
                f"ESCALATE to producer (computed escalate-by {stamp(target)}, "
                f"latest navy submit {stamp(latest)}): R17 outcome unknown; "
                "index stale since 09:00:50. Options: wait, or risk a duplicate. "
                "No blind order placed."
            )

    def on_deadline(self) -> None:
        self._maybe_escalate()

    def _log(self, message: str, at: int | None = None) -> None:
        when = self.queue.now if at is None else at
        self.log.append(f"{stamp(when)}  {message}")
