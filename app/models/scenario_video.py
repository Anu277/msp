from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseScenarioVideo(ConfigModel):
    scenario_id: int
    video_id: int

class DBScenarioVideo(DBCoreModel, BaseScenarioVideo):
    class Meta:
        table_name: str = "scenario_videos"

class BaseScenarioVideoID(BaseScenarioVideo):
    id: int
