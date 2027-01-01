"""Deterministic offline statement adapter; this is not an LLM."""
from .domain import Authority, OrderHistory
from .interpretation import (
    CONDITION_ALIASES,
    STOP_CONDITION,
    SWITCH_CONDITION,
    AuthorityCandidate,
    AuthorityError,
)
from .messages import (
    STOP_MESSAGE,
    STOP_PARAPHRASE,
    SWITCH_MESSAGE,
    SWITCH_PARAPHRASE,
)


class UnsupportedMessageError(AuthorityError):
    """The deterministic offline adapter has no rule for this language."""


def normalize_statement(message: str) -> str:
    return " ".join(message.casefold().split())


KNOWN_STATEMENTS = {
    normalize_statement(SWITCH_MESSAGE): ("navy", 1, SWITCH_CONDITION),
    normalize_statement(SWITCH_PARAPHRASE): ("navy", 1, SWITCH_CONDITION),
    normalize_statement(STOP_MESSAGE): ("stop", 1, STOP_CONDITION),
    normalize_statement(STOP_PARAPHRASE): ("stop", 1, STOP_CONDITION),
}


class OfflineAuthorityInterpreter:
    """Map only known statements to candidates; perform no model inference."""

    label = "deterministic offline statement adapter (not an LLM)"

    def interpret(
        self,
        producer_message: str,
        history: OrderHistory | None = None,
    ) -> AuthorityCandidate:
        if not isinstance(producer_message, str):
            raise UnsupportedMessageError("producer_message must be a string")
        known = KNOWN_STATEMENTS.get(normalize_statement(producer_message))
        if known is None:
            raise UnsupportedMessageError(
                "unsupported producer_message for deterministic offline adapter "
                "(not an LLM); inject a JsonModel interpreter or use a known statement"
            )
        goal, max_runs, condition = known
        return AuthorityCandidate(goal, max_runs, condition)


def statement_for_authority(authority: Authority) -> str:
    """Translate only legacy built-ins; custom typed input is unsupported."""
    condition = CONDITION_ALIASES.get(authority.condition, authority.condition)
    if authority.goal == "navy" and authority.max_runs == 1:
        if condition == SWITCH_CONDITION:
            return SWITCH_MESSAGE
    if authority.goal == "stop" and authority.max_runs == 1:
        if condition == STOP_CONDITION:
            return STOP_MESSAGE
    raise UnsupportedMessageError(
        "legacy Scenario.authority supports only the built-in SWITCH and STOP values; "
        "use Scenario.producer_message with an injected interpreter"
    )
