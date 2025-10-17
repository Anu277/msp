from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaselearningVideo(ConfigModel):
    learning_id: int
    video_id: int

class DBlearningVideo(DBCoreModel, BaselearningVideo):
    class Meta:
        table_name: str = "learning_videos"

class BaselearningVideoID(BaselearningVideo):
    id: int
