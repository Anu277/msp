from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseVideo(ConfigModel):
    link: str
    transcript: str
    duration: int
    thumbnail_link: str | None = None
    captions_link: str | None = None

class DBVideo(DBCoreModel, BaseVideo):
    class Meta:
        table_name: str = "videos"

class BaseVideoID(BaseVideo):
    id: int
