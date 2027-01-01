"""Press-desk agent with untrusted interpretation and deterministic recovery."""
from hackorbit.model_protocol import ModelAdapterError

from . import messages
from .decisions import Action, authority_decision
from .dispatcher import OrderDispatcher
from .domain import Authority, Status, escalation_time, latest_navy_submit, stamp
from .events import EventQueue
from .interpretation import (
    AuthorityError,
    AuthorityInterpreter,
    validate_authority,
)
from .offline import OfflineAuthorityInterpreter
from .shop import PrintShop
from .status import StatusTracker


class PressAgent:
    def __init__(
        self,
        queue: EventQueue,
        shop: PrintShop,
        interpreter: AuthorityInterpreter | None = None,
        read_history: bool = True,
    ) -> None:
        self.queue = queue
        self.shop = shop
        self.interpreter = (
            interpreter if interpreter is not None else OfflineAuthorityInterpreter()
        )
        self.read_history = read_history
        self.status_tracker = StatusTracker(self._log)
        self.statuses = self.status_tracker.statuses
        self.authority: Authority | None = None
        self.interpretation_error: str | None = None
        self.cancel_requested = False
        self.navy_sent = False
        self.navy_runs = 0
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
        accepted = self.status_tracker.apply(event_time, status, key, delivered_at, via)
        if not accepted:
            return
        if key == self.keys.get("red"):
            self.decide()
        else:
            self._log("navy run confirmed - exactly one batch will print", at=delivered_at)

    def on_ack(self, event_time: int, key: str, delivered_at: int) -> None:
        self._log(messages.cancel_ack(key), at=delivered_at)

    def parse_instruction(self, producer_message: str) -> None:
        try:
            history = self.shop.history_snapshot() if self.read_history else None
            candidate = self.interpreter.interpret(producer_message, history)
            authority = validate_authority(candidate)
        except (AuthorityError, ModelAdapterError) as error:
            self.authority = None
            self.interpretation_error = str(error)
            self._log(f"INTERPRETATION REJECTED: {error}")
            self.decide()
            return
        self.authority = authority
        self.interpretation_error = None
        self._log(
            f"producer instruction parsed -> goal={authority.goal}, "
            f"max_runs={authority.max_runs}, condition='{authority.condition}'"
        )
        self.decide()

    def red_status(self) -> Status | None:
        entry = self.statuses.get(self.keys.get("red", ""))
        return entry[1] if entry else None

    def decide(self) -> None:
        if self.interpretation_error is not None:
            if not self.escalated:
                self.escalated = True
                self._log(
                    "ESCALATE to producer: authority is ambiguous or invalid; "
                    "no cancel or new order placed"
                )
            return
        decision = authority_decision(
            self.authority,
            self.red_status(),
            self.cancel_requested,
            self.navy_runs,
            self.queue.now,
            self.shop.timing,
        )
        self._log(decision.message)
        if decision.action is Action.CANCEL_RED:
            self.cancel_requested = True
            self.shop.request_cancel(self.keys["red"])
        elif decision.action is Action.SEND_NAVY:
            run = self.navy_runs + 1
            intent_id = None if run == 1 else f"authority:navy:{run}"
            self.send_order("R17", "navy", intent_id=intent_id)
            self.navy_runs = run
            self.navy_sent = True
        elif decision.action is Action.ESCALATE:
            self.escalated = True

    def on_timeout(self) -> None:
        self._log(messages.TIMEOUT)
        known = self.shop.index_lookup()
        self._log(messages.stale_index_message(stamp(self.shop.index_as_of), len(known)))

    def _maybe_escalate(self) -> None:
        if self.escalated or self.red_status() is not None:
            return
        target = escalation_time(self.shop.timing)
        latest = latest_navy_submit(self.shop.timing)
        if self.queue.now >= target:
            self.escalated = True
            self._log(messages.escalation_message(stamp(target), stamp(latest)))

    def on_deadline(self) -> None:
        self._maybe_escalate()

    def _log(self, message: str, at: int | None = None) -> None:
        when = self.queue.now if at is None else at
        self.log.append(f"{stamp(when)}  {message}")
