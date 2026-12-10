import pytest

from evalforge.datasets.jsonl import InvalidUploadError, parse_upload


def detail_of(raw: bytes) -> str:
    with pytest.raises(InvalidUploadError) as exc_info:
        parse_upload(raw)
    return str(exc_info.value.detail)


def test_parses_items_and_skips_blank_lines() -> None:
    items = parse_upload(
        b'{"input": {"q": "a"}}\n'
        b"\n"
        b'{"input": {"q": "b"}, "expected": "B", "metadata": {"tag": "x"}}\n'
    )
    assert [item.input for item in items] == [{"q": "a"}, {"q": "b"}]
    assert items[0].expected is None
    assert items[1].metadata == {"tag": "x"}


def test_invalid_json_reports_line_number() -> None:
    assert "Line 2" in detail_of(b'{"input": {}}\n{not json}\n')


def test_missing_input_is_rejected() -> None:
    detail = detail_of(b'{"expected": "4"}\n')
    assert "Line 1" in detail
    assert "input" in detail


def test_unknown_fields_are_rejected() -> None:
    assert "Line 1" in detail_of(b'{"input": {}, "expeted": "typo"}\n')


def test_empty_file_is_rejected() -> None:
    assert "no items" in detail_of(b"\n\n")


def test_non_utf8_is_rejected() -> None:
    assert "UTF-8" in detail_of(b"\xff\xfe\x00")
