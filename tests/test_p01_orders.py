"""Order identity, idempotency, and submission-window validation."""
import pytest

from p01_press.agent import PressAgent
from p01_press.domain import DEADLINE, clock
from p01_press.events import EventQueue
from p01_press.scenarios import SWITCH
from p01_press.shop import PrintShop, Scenario


def make_agent() -> tuple[PressAgent, PrintShop]:
    queue = EventQueue()
    shop = PrintShop(queue, Scenario(authority=SWITCH, timeline={}))
    return PressAgent(queue, shop), shop


def test_same_intent_retry_reuses_key_and_deduplicates() -> None:
    agent, shop = make_agent()
    agent.send_order("R17", "red", intent_id="intent-A")
    key = agent.intent_keys["intent-A"]
    agent.send_order("R17", "red", intent_id="intent-A")
    assert len(shop.orders) == 1
    assert shop.orders[key].key == key
    assert agent.intent_keys["intent-A"] == key
    assert any("retry R17 (red) with same idempotency-key" in line for line in agent.log)


def test_deliberate_new_intent_gets_a_fresh_key() -> None:
    agent, shop = make_agent()
    agent.send_order("R17", "red", intent_id="intent-A")
    agent.send_order("R17", "red", intent_id="intent-B")
    assert len(shop.orders) == 2
    assert agent.intent_keys["intent-A"] != agent.intent_keys["intent-B"]


def test_intent_id_cannot_be_reused_for_a_different_payload() -> None:
    agent, _ = make_agent()
    agent.send_order("R17", "red", intent_id="intent-A")
    with pytest.raises(ValueError, match="already used"):
        agent.send_order("R18", "red", intent_id="intent-A")


def test_new_order_at_queue_close_is_rejected() -> None:
    agent, shop = make_agent()
    agent.queue.now = DEADLINE
    agent.send_order("R18", "red", intent_id="late")
    assert shop.orders == {}
    assert "queue closed" in agent.log[-1]
    assert "late" not in agent.intent_keys


def test_shop_enforces_the_same_navy_cutoff() -> None:
    _, shop = make_agent()
    shop.queue.now = clock("09:02:47")
    with pytest.raises(ValueError, match="navy submission window closed"):
        shop.submit("R17", "navy", "late-navy")
    assert shop.orders == {}
