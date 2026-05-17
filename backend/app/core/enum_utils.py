from enum import Enum
from typing import Any


def enum_value(value: Any) -> str:
    """Return the string value of an enum member or an already-normalised string."""
    if isinstance(value, Enum):
        return str(value.value)
    return str(value)
