"""What a model call costs, estimated from its token counts and the providers' list prices.

The prices are a plain table in the code: neither provider has an API for them, and a table
in git shows when each price changed. Update it, and PRICES_AS_OF, from:
  https://platform.claude.com/docs/en/about-claude/pricing
  https://developers.openai.com/api/docs/pricing

Costs are worked out when a run is read, not saved with it. So the saved facts are the token
counts, and two runs are always compared at the same prices.
"""

import re
from dataclasses import dataclass

PRICES_AS_OF = "2026-12-28"


@dataclass(frozen=True)
class Price:
    """US dollars per million tokens. Some models charge more once a prompt is very long."""

    input: float
    output: float
    long_over: int | None = None  # prompts with more input tokens than this pay the long prices
    long_input: float = 0.0
    long_output: float = 0.0


def _long(input_: float, output: float) -> Price:
    """OpenAI's flagships: above 272,000 input tokens, input costs 2x and output 1.5x."""
    return Price(input_, output, 272_000, input_ * 2, output * 1.5)


PRICES: dict[str, dict[str, Price]] = {
    "anthropic": {
        "claude-fable-5-2": Price(8, 40),
        "claude-fable-5-1": Price(10, 50),
        "claude-fable-5": Price(10, 50),
        "claude-opus-5-6": Price(4, 20),
        "claude-opus-5-5": Price(4, 20),
        "claude-opus-5": Price(5, 25),
        "claude-opus-4-8": Price(5, 25),
        "claude-opus-4-7": Price(5, 25),
        "claude-opus-4-6": Price(5, 25),
        "claude-opus-4-5": Price(5, 25),
        "claude-sonnet-5-6": Price(2, 10),
        "claude-sonnet-5-5": Price(2, 10),
        "claude-sonnet-5": Price(2, 10),
        "claude-sonnet-4-6": Price(3, 15),
        "claude-haiku-5-5": Price(0.10, 0.50, 100_000, 0.50, 2.50),
        "claude-haiku-4-5": Price(1, 5),
    },
    "openai": {
        "gpt-6.3-astra": _long(8, 40),
        "gpt-6.2-astra": _long(8, 40),
        "gpt-6-astra": _long(10, 50),
        "gpt-6.2-sol": _long(2, 10),
        "gpt-6.1-sol": _long(2, 10),
        "gpt-6-sol": _long(2, 10),
        "gpt-6.1-terra": _long(1, 5),
        "gpt-6-luna": _long(0.10, 0.50),
        "gpt-5.6-sol": _long(5, 30),
        "gpt-5.6-terra": _long(2, 12),
        "gpt-5.6-luna": _long(0.20, 1.20),
        "gpt-5.5": _long(5, 30),
        "gpt-5.4": _long(2.50, 15),
        "gpt-5.4-mini": Price(0.75, 4.50),
        "gpt-5.4-nano": Price(0.20, 1.25),
        "gpt-5.2": Price(1.75, 14),
        "gpt-5.1": Price(1.25, 10),
        "gpt-4.1": Price(2, 8),
        "gpt-4.1-mini": Price(0.40, 1.60),
        "gpt-4o": Price(2.50, 10),
        "gpt-4o-mini": Price(0.15, 0.60),
    },
}

# "claude-haiku-4-5-20251001" and "gpt-4o-mini-2024-07-18" are dated copies of a model.
_DATE = re.compile(r"-(\d{8}|\d{4}-\d{2}-\d{2})$")


def price_of(provider: str, model: str) -> Price | None:
    """The model's price, or None if we don't know it. Never guesses from a similar name."""
    return PRICES.get(provider, {}).get(_DATE.sub("", model))


def call_cost(
    price: Price | None, input_tokens: int | None, output_tokens: int | None
) -> float | None:
    """Dollars for one call, or None if the price or the token counts are unknown."""
    if price is None or input_tokens is None or output_tokens is None:
        return None
    is_long = price.long_over is not None and input_tokens > price.long_over
    per_input = price.long_input if is_long else price.input
    per_output = price.long_output if is_long else price.output
    return (input_tokens * per_input + output_tokens * per_output) / 1_000_000
