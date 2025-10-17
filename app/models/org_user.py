from __future__ import annotations
from typing import Optional

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseOrgUser(ConfigModel):
    user_id: int
    org_user_role_id: Optional[int] = None
    department_id: int
    organisation_id: int
    flagged: bool
    rank: int
    id_username: str

class DBOrgUser(DBCoreModel, BaseOrgUser):
    class Meta:
        table_name: str = "org_users"

class BaseOrgUserID(BaseOrgUser):
    id: int


