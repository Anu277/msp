from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel
from typing import Optional

class BaseOrgSupervisor(ConfigModel):
    user_id: int
    org_user_role_id: Optional[int] = None
    department_id: int
    organisation_id: int
    flagged: bool
    rank: int
    id_username: str


class DBOrgSupervisor(DBCoreModel, BaseOrgSupervisor):
    class Meta:
        table_name: str = "org_supervisors"

class BaseOrgSupervisorID(BaseOrgSupervisor):
    id: int


