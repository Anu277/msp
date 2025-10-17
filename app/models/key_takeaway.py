from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseKeyTakeaway(ConfigModel):
    section_id: int
    takeaway: str

class DBKeyTakeaway(DBCoreModel, BaseKeyTakeaway):
    class Meta:
        table_name: str = "key_takeaways"

class BaseKeyTakeawayID(BaseKeyTakeaway):
    id: int
