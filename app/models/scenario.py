from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseScenario(ConfigModel):
    section_id: int
    introduction: str

class DBScenario(DBCoreModel, BaseScenario):
    class Meta:
        table_name: str = "scenarios"

class BaseScenarioID(BaseScenario):
    id: int
