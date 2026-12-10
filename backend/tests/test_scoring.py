import pytest

from evalforge.runs.scoring import normalize, score


def test_normalize_ignores_case_spaces_and_edge_punctuation() -> None:
    assert normalize("  The   Capital is PARIS. ") == "the capital is paris"
    assert normalize('"Abuja"') == "abuja"


@pytest.mark.parametrize(
    ("output", "expected", "passed"),
    [
        ("Paris", "Paris", True),
        ("paris.", "Paris", True),
        ("Paris, France", "Paris", False),
        ("4", 4, True),
        ("Naypyidaw", ["Naypyidaw", "Nay Pyi Taw"], True),
        ("Nay Pyi Taw", ["Naypyidaw", "Nay Pyi Taw"], True),
        ("Yangon", ["Naypyidaw", "Nay Pyi Taw"], False),
    ],
)
def test_exact_match(output: str, expected: object, passed: bool) -> None:
    assert score("exact_match", output, expected) is passed


@pytest.mark.parametrize(
    ("output", "expected", "passed"),
    [
        ("The capital of France is Paris.", "Paris", True),
        ("I think it's paris", "Paris", True),
        ("Parisian food is great", "Paris", False),  # whole words only
        ("The answer is 1984", 4, False),
        ("2 + 2 = 4", 4, True),
    ],
)
def test_contains(output: str, expected: object, passed: bool) -> None:
    assert score("contains", output, expected) is passed


def test_items_without_an_expected_answer_are_not_scored() -> None:
    assert score("exact_match", "anything", None) is None
    assert score("contains", "anything", "  ") is None


def test_unknown_scorer_is_an_error() -> None:
    with pytest.raises(ValueError, match="Unknown scorer"):
        score("vibes", "Paris", "Paris")
