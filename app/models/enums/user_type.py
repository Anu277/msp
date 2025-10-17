from __future__ import annotations

from enum import Enum


class UserTypesEnum(str, Enum):
    OrgUser: str = "OrgUser"
    OrgSupervisor: str = "OrgSupervisor"
    OrgAdmin: str = "OrgAdmin"
    LNAdmin: str = "LNAdmin"
    BKLSuperAdmin: str = "BKLSuperAdmin"

    @classmethod
    def has_value(cls, value) -> bool:
        return value.upper() in cls._value2member_map_

    @classmethod
    def list(cls) -> list[str]:
        return list(map(lambda c: c.value, UserTypesEnum))
