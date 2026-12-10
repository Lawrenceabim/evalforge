"""Safe prompt templating: only {name} placeholders, filled from a dataset item's input.

We deliberately don't use str.format(): it allows things like {question.__class__},
which would let a template poke at Python internals.
"""

import json
import re
from typing import Any

PLACEHOLDER = re.compile(r"\{(\w+)\}")


class MissingVariableError(KeyError):
    """The template uses a {name} that the item's input doesn't have."""


def placeholders(template: str) -> set[str]:
    return set(PLACEHOLDER.findall(template))


def render(template: str, variables: dict[str, Any]) -> str:
    def substitute(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in variables:
            raise MissingVariableError(name)
        value = variables[name]
        return value if isinstance(value, str) else json.dumps(value)

    return PLACEHOLDER.sub(substitute, template)
