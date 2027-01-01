"""Legacy chat-only baseline: acts without checking order history."""
from hackorbit.model_protocol import ModelAdapterError

from .domain import Authority, Status, stamp
from .events import EventQueue
from .interpretation import AuthorityError, AuthorityInterpreter, validate_authority
from .offline import OfflineAuthorityInterpreter
from .shop import PrintShop


class ChatOnlyAgent:
    def __init__(
        self,
        queue: EventQueue,
        shop: PrintShop,
        interpreter: AuthorityInterpreter | None = None,
    ) -> None:
        self.queue = queue
        self.shop = shop
        self.interpreter = (
            interpreter if interpreter is not None else OfflineAuthorityInterpreter()
        )
        self.keys: dict[str, str] = {}
        self.authority: Authority | None = None
        self.interpretation_error: str | None = None
        self.believes_red_absent = False
        self.cancel_requested = False
        self.escalated = False
        self.log: list[str] = []

    def send_order(self, ref: str, colour: str) -> None:
        key = f"{ref}-{colour}-{len(self.keys)}"
        self.keys[colour] = key
        self._log(f"submit {ref} ({colour})")
        self.shop.submit(ref, colour, key)

    def on_timeout(self) -> None:
        self.believes_red_absent = not self.shop.index_lookup()
        self._log(f"index lists no order -> assumes R17 never arrived: {self.believes_red_absent}")

    def parse_instruction(self, producer_message: str) -> None:
        try:
            candidate = self.interpreter.interpret(producer_message)
            authority = validate_authority(candidate)
        except (AuthorityError, ModelAdapterError) as error:
            self.authority = None
            self.interpretation_error = str(error)
            self.escalated = True
            self._log(f"ESCALATE: invalid chat-only interpretation; no order: {error}")
            return
        self.authority = authority
        self.interpretation_error = None
        if authority.goal == "stop":
            self._cancel_red()
        elif self.believes_red_absent and "navy" not in self.keys:
            self._log("producer wants navy and the index shows nothing -> orders navy now")
            self.send_order("R17", "navy")

    def on_status(self, event_time: int, status: Status, key: str, delivered_at: int) -> None:
        self._log(f"takes the last message received as current: {status.name}", at=delivered_at)
        if key == self.keys.get("red") and status is Status.QUEUED and self.authority is not None:
            self._cancel_red()

    def on_ack(self, event_time: int, key: str, delivered_at: int) -> None:
        self._log("cancel ACK -> treats red as cancelled", at=delivered_at)

    def on_deadline(self) -> None:
        self._log("deadline reached; reports no uncertainty")

    def _cancel_red(self) -> None:
        if self.cancel_requested:
            return
        self.cancel_requested = True
        self._log("requests cancel of red")
        self.shop.request_cancel(self.keys["red"])

    def _log(self, message: str, at: int | None = None) -> None:
        when = self.queue.now if at is None else at
        self.log.append(f"{stamp(when)}  {message}")
