from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel
from datetime import date

class BaseUserFavorites(ConfigModel):
    user_id: int
    section_id: int

class DBUserFavorites(DBCoreModel, BaseUserFavorites):
    class Meta:
        table_name: str = "user_favorites"

class BaseUserFavoritesID(BaseUserFavorites):
    id: int
