from __future__ import annotations

from pydantic.networks import EmailStr
from app.exceptions import  base as base_exceptions, user as user_exceptions
from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel
from app.models.enums.user_type import UserTypesEnum
from app.models.token import BaseToken

class BaseUser(ConfigModel):
    first_name: str
    last_name: str
    email: EmailStr
    type: UserTypesEnum


class DBUser(DBCoreModel, BaseUser):
    class Meta:
        table_name: str = "users"


class BaseUserID(BaseUser):
    id: int


class BaseUserIDToken(BaseUserID):
    token: str | None = None


class DBUserBaseToken(DBUser):
    id: int
    base_token: BaseToken
