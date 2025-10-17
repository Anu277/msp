from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel


def to_camel_case(string: str) -> str:
    return "".join(
        word if index == 0 else word.capitalize()
        for index, word in enumerate(string.split("_"))
    )


class ConfigModel(BaseModel):
    model_config = {
        "populate_by_name": True,
        "use_enum_values": True,
        "str_strip_whitespace": True,
        "alias_generator": to_camel_case,
        "from_attributes": True,
        "json_encoders": {
            datetime: lambda dt: dt.replace(tzinfo=timezone.utc)
            .isoformat()
            .replace("+00:00", "Z")
        },
    }

    @classmethod
    def from_dict(cls, data: dict):
        return cls(**data)
