"""Scorers: decide whether a model's answer counts as correct.

They are plain functions with no I/O, so they're cheap to unit-test and easy to add to.
`expected` can be a single answer or a list of acceptable answers.
"""

import json
import re
from typing import Any, Literal

Scorer = Literal["exact_match", "contains", "llm_judge"]

_WHITESPACE = re.compile(r"\s+")
_EDGE_CHARS = " \"'`.,!?;:"


def normalize(text: str) -> str:
    """'  Paris. ' and 'paris' should match: ignore case, extra spaces and edge punctuation."""
    return _WHITESPACE.sub(" ", text.casefold()).strip(_EDGE_CHARS)


def _answers(expected: Any) -> list[str]:
    values = expected if isinstance(expected, list) else [expected]
    answers = []
    for value in values:
        if value is None:
            continue
        text = value if isinstance(value, str) else json.dumps(value)
        if normalized := normalize(text):
            answers.append(normalized)
    return answers


def _contains(output: str, answer: str) -> bool:
    # Whole words only, so an expected "4" doesn't match "1984".
    return re.search(rf"(?<!\w){re.escape(answer)}(?!\w)", output) is not None


def score(scorer: str, output: str, expected: Any) -> bool | None:
    """True/False for pass/fail, or None when the item has no expected answer to check."""
    answers = _answers(expected)
    if not answers:
        return None
    got = normalize(output)
    if scorer == "exact_match":
        return got in answers
    if scorer == "contains":
        return any(_contains(got, answer) for answer in answers)
    raise ValueError(f"Unknown scorer: {scorer}")
