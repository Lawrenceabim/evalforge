import pytest

from evalforge.runs.pricing import Price, call_cost, price_of


def test_known_models_have_a_price() -> None:
    assert price_of("anthropic", "claude-opus-5-6") == Price(4, 20)
    assert price_of("openai", "gpt-4o-mini") == Price(0.15, 0.60)


@pytest.mark.parametrize(
    ("provider", "dated", "model"),
    [
        ("anthropic", "claude-haiku-4-5-20251001", "claude-haiku-4-5"),
        ("openai", "gpt-4o-mini-2024-07-18", "gpt-4o-mini"),
    ],
)
def test_a_dated_model_costs_the_same(provider: str, dated: str, model: str) -> None:
    assert price_of(provider, dated) == price_of(provider, model) is not None


@pytest.mark.parametrize(
    ("provider", "model"),
    [("openai", "gpt-4o-minimal"), ("openai", "claude-opus-5-6"), ("documind", "a/b")],
)
def test_an_unknown_model_has_no_price_instead_of_a_guess(provider: str, model: str) -> None:
    assert price_of(provider, model) is None


def test_cost_adds_input_and_output() -> None:
    assert call_cost(Price(4, 20), 1_000_000, 500_000) == pytest.approx(14)


def test_long_prompts_pay_the_long_price_for_the_whole_call() -> None:
    price = price_of("anthropic", "claude-haiku-5-5")
    assert call_cost(price, 100_000, 1_000) == pytest.approx(0.0105)
    assert call_cost(price, 100_001, 1_000) == pytest.approx(0.0525005)


def test_unknown_is_none_and_never_zero() -> None:
    assert call_cost(None, 10, 10) is None
    assert call_cost(Price(1, 1), None, None) is None
    assert call_cost(Price(1, 1), 0, 0) == 0
