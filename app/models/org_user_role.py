from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseOrgUserRoles(ConfigModel):
    name: str
    organisation_id: int

class DBOrgUserRoles(DBCoreModel, BaseOrgUserRoles):
    class Meta:
        table_name: str = "org_user_roles"

class BaseOrgUserRolesID(BaseOrgUserRoles):
    id: int


