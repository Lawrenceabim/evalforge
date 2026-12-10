from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from evalforge.core.errors import DomainError

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_ITEMS = 5_000
MAX_ERRORS_SHOWN = 5


class InvalidUploadError(DomainError):
    status_code = 422
    title = "Invalid dataset file"


class ItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    input: dict[str, Any]
    expected: Any = None
    metadata: dict[str, Any] = Field(default_factory=dict)


def parse_upload(raw: bytes) -> list[ItemIn]:
    """Turn an uploaded JSONL file into validated items, or explain exactly what's wrong."""
    if len(raw) > MAX_UPLOAD_BYTES:
        raise InvalidUploadError("File is larger than 5 MB.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InvalidUploadError("File must be UTF-8 text.") from exc

    items: list[ItemIn] = []
    errors: list[str] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            items.append(ItemIn.model_validate_json(line))
        except ValidationError as exc:
            first = exc.errors()[0]
            where = ".".join(str(part) for part in first["loc"])
            errors.append(f"Line {line_no}: {where + ': ' if where else ''}{first['msg']}")

    if errors:
        shown = "; ".join(errors[:MAX_ERRORS_SHOWN])
        hidden = len(errors) - MAX_ERRORS_SHOWN
        raise InvalidUploadError(shown + (f" (and {hidden} more)" if hidden > 0 else ""))
    if not items:
        raise InvalidUploadError("The file contains no items.")
    if len(items) > MAX_ITEMS:
        raise InvalidUploadError(f"Too many items: {len(items)} (max {MAX_ITEMS:,}).")
    return items
