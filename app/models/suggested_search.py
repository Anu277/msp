from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseSuggestedSearch(ConfigModel):
    content: str
    organisation_id: int

class DBSuggestedSearch(DBCoreModel, BaseSuggestedSearch):
    class Meta:
        table_name: str = "suggested_searches"

class BaseSuggestedSearchID(BaseSuggestedSearch):
    id: int
