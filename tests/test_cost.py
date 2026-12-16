"""Cost per model call, from its token counts and the price table."""

import pytest
from conftest import SAMPLE_BILL
from test_tracing import model, traced, tracing_on  # noqa: F401 (tracing_on is a fixture)

from billflow.extraction import anthropic_adapter
from billflow.extraction.schema import Bill
from billflow.telemetry import pricing


@pytest.mark.parametrize(
    ("name", "sent", "received", "usd"),
    [
        ("claude-opus-5-5", 1_000_000, 0, 4.0),
        ("claude-opus-5-5", 0, 1_000_000, 20.0),
        ("claude-opus-5-5", 2000, 500, 0.018),
        ("claude-haiku-5-5", 100_000, 1000, 0.0105),  # the last prompt at the low price
        ("claude-haiku-5-5", 100_001, 1000, 0.0525005),  # longer prompts cost more
    ],
)
def test_cost_is_tokens_times_the_listed_price(
    name: str, sent: int, received: int, usd: float
) -> None:
    assert pricing.cost_usd(name, sent, received) == pytest.approx(usd, rel=1e-9)


def test_the_price_table_is_what_sets_the_price() -> None:
    table = {"some-model": {"input": 7.0, "output": 11.0}}
    assert pricing.cost_usd("some-model", 3, 5, table) == pytest.approx(76e-6, rel=1e-9)
    assert pricing.cost_usd("claude-opus-5-5", 3, 5, table) is None


def test_the_models_billflow_uses_by_default_have_a_price() -> None:
    for name in (anthropic_adapter.MODEL, anthropic_adapter.CLASSIFY_MODEL):
        assert pricing.cost_usd(name, 1000, 1000)


@pytest.mark.parametrize(("name", "usd"), [("claude-opus-5-5", 0.001768), ("unlisted", None)])
def test_a_model_call_span_carries_its_cost_when_the_model_has_a_price(
    name: str, usd: float | None
) -> None:
    extractor = model(SAMPLE_BILL.model_dump_json(), "end_turn", (222, 44), name)
    (call,) = traced(lambda: extractor.extract("a bill", Bill))
    cost = (call.attributes or {}).get("gen_ai.usage.cost")
    assert cost == (None if usd is None else pytest.approx(usd, rel=1e-9))
