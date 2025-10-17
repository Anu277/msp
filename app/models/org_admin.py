from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseOrgAdmin(ConfigModel):
    user_id: int

class DBOrgAdmin(DBCoreModel, BaseOrgAdmin):
    class Meta:
        table_name: str = "org_admins"

class BaseOrgAdminID(BaseOrgAdmin):
    id: int


