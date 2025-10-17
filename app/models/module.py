from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseModule(ConfigModel):
    name: str
    organisation_id: int

class DBModule(DBCoreModel, BaseModule):
    class Meta:
        table_name: str = "modules"

class BaseModuleID(BaseModule):
    id: int
