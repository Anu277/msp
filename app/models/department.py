from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseDepartment(ConfigModel):
    name: str
    organisation_id: int

class DBDepartment(DBCoreModel, BaseDepartment):
    class Meta:
        table_name: str = "departments"

class BaseDepartmentID(BaseDepartment):
    id: int


