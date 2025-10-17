from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel
from app.exceptions import base as base_exceptions
from databases import Database
class BaseUserActivityLog(ConfigModel):
    user_id: int
    section_id: int
    progress: int
    views: int

class DBUserActivityLog(DBCoreModel, BaseUserActivityLog):
    class Meta:
        table_name: str = "user_activity_logs"

    @classmethod
    async def fetch_activity(
        cls,
        sql_driver: Database,
        flagged: bool,
        sorted_by: str | None,
        per_page: int = 10,
        page: int = 1,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ):
        query = """
            SELECT 
                u.first_name,
                u.last_name,
                r.name AS role,
                d.name AS department,
                COALESCE(ual.progress, 0) AS progress
            FROM 
                org_users ou
            JOIN 
                users u ON ou.user_id = u.id
            JOIN 
                org_user_roles r ON ou.org_user_role_id = r.id
            JOIN 
                departments d ON ou.department_id = d.id
            INNER JOIN 
                user_activity_logs ual ON ou.user_id = ual.user_id
            WHERE 
                ou.flagged = :flagged
                AND ou.deleted_at IS NULL
            """

        values ={"flagged": flagged}
        
        if sorted_by:
            if sorted_by=='role':
                query += " order by r.name"
            elif sorted_by=='name':
                query += " order by u.last_name, u.first_name"
            elif sorted_by=='department':
                query += " order by d.name"
            elif sorted_by=='progress':
                query += " order by progress"
        else:
            query+=" order by progress, u.last_name, u.first_name"
        query += " LIMIT :limit OFFSET :offset"
        values["limit"] = int(per_page)
        values["offset"] = (int(page) - 1) * int(per_page)
        
        results = await sql_driver.fetch_all(query, values)
        return results


class BaseUserActivityLogID(BaseUserActivityLog):
    id: int
