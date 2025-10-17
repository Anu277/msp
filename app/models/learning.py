from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class Baselearning(ConfigModel):
    section_id: int

class DBlearning(DBCoreModel, Baselearning):
    class Meta:
        table_name: str = "learnings"

class BaselearningID(Baselearning):
    id: int
