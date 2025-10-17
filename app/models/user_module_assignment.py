from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseUserModuleAssignment(ConfigModel):
    org_user_role_id: int
    module_id: int
    section_id: int

class DBUserModuleAssignment(DBCoreModel, BaseUserModuleAssignment):
    class Meta:
        table_name: str = "user_module_assignments"

class BaseUserModuleAssignmentID(BaseUserModuleAssignment):
    id: int


