from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseOrganisation(ConfigModel):
    name: str
    popup_interval_seconds: int

class DBOrganisation(DBCoreModel, BaseOrganisation):
    class Meta:
        table_name: str = "organisations"

class BaseOrganisationID(BaseOrganisation):
    id: int


