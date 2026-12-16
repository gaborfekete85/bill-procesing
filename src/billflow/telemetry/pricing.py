"""What a model call cost, from its token counts and the price table in prices.toml."""

import tomllib
from collections.abc import Mapping
from pathlib import Path

PRICES: Mapping[str, Mapping[str, float]] = tomllib.loads(
    Path(__file__).with_name("prices.toml").read_text()
)


def cost_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
    prices: Mapping[str, Mapping[str, float]] = PRICES,
) -> float | None:
    """None when the table has no price for the model: unknown is not free."""
    price = prices.get(model)
    if price is None:
        return None
    # simplest: no cache or batch prices, because BillFlow uses neither yet
    long = "long_prompt_over" in price and input_tokens > price["long_prompt_over"]
    prefix = "long_" if long else ""
    sent = input_tokens * price[f"{prefix}input"]
    return (sent + output_tokens * price[f"{prefix}output"]) / 1_000_000
