from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseLNAdmin(ConfigModel):
    user_id: int

class DBLNAdmin(DBCoreModel, BaseLNAdmin):
    class Meta:
        table_name: str = "ln_admins"

class BaseLNAdminID(BaseLNAdmin):
    id: int


