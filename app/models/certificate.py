from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel
from datetime import date

class BaseCertificates(ConfigModel):
    user_id: int
    date_issued: date

class DBCertificates(DBCoreModel, BaseCertificates):
    class Meta:
        table_name: str = "certificates"

class BaseCertificatesID(BaseCertificates):
    id: int


