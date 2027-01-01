"""Idempotent order submission and logical-intent identity."""
from collections.abc import Callable

from .policy import submission_error
from .shop import PrintShop


class OrderDispatcher:
    def __init__(self, shop: PrintShop, log: Callable[[str], None]) -> None:
        self.shop = shop
        self._log = log
        self.keys: dict[str, str] = {}
        self.intent_keys: dict[str, str] = {}
        self.intent_payloads: dict[str, tuple[str, str]] = {}

    def send(self, ref: str, colour: str, intent_id: str | None = None) -> None:
        """Retry one logical intent safely; pass a fresh intent_id for a deliberate new run."""
        logical_id = intent_id or f"legacy:{ref}:{colour}"
        payload = (ref, colour)
        existing_payload = self.intent_payloads.get(logical_id)
        if existing_payload is not None and existing_payload != payload:
            raise ValueError(f"intent {logical_id!r} was already used for {existing_payload!r}")
        key = self.intent_keys.get(logical_id)
        if key is None:
            error = submission_error(colour, self.shop.queue.now, self.shop.timing)
            if error is not None:
                self._log(error)
                return
            key = f"{ref}-{colour}-{len(self.intent_keys)}"
            self.intent_payloads[logical_id] = payload
            self.intent_keys[logical_id] = key
            self._log(f"submit {ref} ({colour}) idempotency-key={key}")
        else:
            self._log(f"retry {ref} ({colour}) with same idempotency-key={key}")
        self.keys[colour] = key
        self.shop.submit(ref, colour, key)
