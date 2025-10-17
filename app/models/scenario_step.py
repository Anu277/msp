from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseScenarioStep(ConfigModel):
    scenario_id: int
    step_number: int
    learning_id: int
    description: str
    name: str

class DBScenarioStep(DBCoreModel, BaseScenarioStep):
    class Meta:
        table_name: str = "scenario_steps"

class BaseScenarioStepID(BaseScenarioStep):
    id: int
