from __future__ import annotations

import json
from dataclasses import fields, is_dataclass
from enum import Enum
from typing import Any


def to_plain(obj: Any) -> Any:
    if is_dataclass(obj) and not isinstance(obj, type):
        data: dict[str, Any] = {"type": type(obj).__name__}
        for field in fields(obj):
            data[field.name] = to_plain(getattr(obj, field.name))
        return data
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, (tuple, list)):
        return [to_plain(item) for item in obj]
    if isinstance(obj, dict):
        return {str(key): to_plain(value) for key, value in obj.items()}
    return obj


def to_json(obj: Any) -> str:
    return json.dumps(to_plain(obj), separators=(",", ":"))
