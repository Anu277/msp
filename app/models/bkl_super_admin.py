from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseBKLSuperAdmin(ConfigModel):
    user_id: int

class DBBKLSuperAdmin(DBCoreModel, BaseBKLSuperAdmin):
    class Meta:
        table_name: str = "bkl_super_admins"

class BaseBKLSuperAdminID(BaseBKLSuperAdmin):
    id: int


