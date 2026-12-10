import pytest

from evalforge.runs.prompt import MissingVariableError, placeholders, render


def test_fills_placeholders_from_the_input() -> None:
    assert render("Q: {question}", {"question": "2+2?"}) == "Q: 2+2?"


def test_non_string_values_become_json() -> None:
    assert render("Data: {rows}", {"rows": [1, 2]}) == "Data: [1, 2]"


def test_json_braces_in_the_template_are_left_alone() -> None:
    template = 'Reply as {"answer": "..."} to: {question}'
    assert placeholders(template) == {"question"}
    assert render(template, {"question": "hi"}) == 'Reply as {"answer": "..."} to: hi'


def test_attribute_access_is_impossible() -> None:
    assert render("{question.__class__}", {"question": "x"}) == "{question.__class__}"


def test_missing_variable_raises() -> None:
    with pytest.raises(MissingVariableError):
        render("{nope}", {})
