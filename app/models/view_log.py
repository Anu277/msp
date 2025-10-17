from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseViewLog(ConfigModel):
    user_id: int
    section_id: int
    is_searched: bool

class DBViewLog(DBCoreModel, BaseViewLog):
    class Meta:
        table_name: str = "view_logs"

    @classmethod
    async def get_analytics(
        cls,
        sql_driver,
        module_id: int | None = None,
        section_name: str | None = None,
        timeframe: str | None = None,
        per_page: int = 10,
        page: int = 1,
        sort_by: str | None = None,
        bypass_exc: bool = False,
        exc: Exception | None = None,
    ):
        q = """
            SELECT COUNT(vl.id) as views, s.id as section_id, s.name as section_name, m.name as module_name, m.id as module_id, s.type, s.updated_at
            FROM sections s
            LEFT JOIN view_logs vl ON vl.section_id = s.id
            LEFT JOIN modules m ON m.id = s.module_id
            where s.deleted_at is NULL
        """

        values = {}

        if module_id:
            q += " AND m.id = :module_id"
            values["module_id"] = module_id

        if section_name:
            q += " AND m.name ILIKE :section_name"
            values["section_name"] = f"%{section_name}%"

        if timeframe:
            if timeframe == '1_year':
                q += " AND vl.created_at >= NOW() - INTERVAL '1 year'"
            elif timeframe == '6_months':
                q += " AND vl.created_at >= NOW() - INTERVAL '6 months'"
            elif timeframe == '1_month':
                q += " AND vl.created_at >= NOW() - INTERVAL '1 month'"

        q+= " GROUP BY vl.section_id, s.name, m.name, m.id, s.type, s.updated_at, s.id"

        if sort_by:
            if sort_by == 'section_name':
                q += " ORDER BY s.name ASC"
            elif sort_by == 'module_name':
                q += " ORDER BY m.name ASC"
            elif sort_by == 'last_updated':
                q += " ORDER BY s.updated_at DESC"
            elif sort_by == 'type':
                q += " ORDER BY s.type ASC"
            elif sort_by == 'views':
                q += " ORDER BY views DESC"
        else:
            q += " ORDER BY views DESC NULLS LAST"

        if per_page and page:
            q += " LIMIT :per_page OFFSET :offset"
            values["per_page"] = int(per_page)
            values["offset"] = (int(page) - 1) * int(per_page)

        results = await sql_driver.fetch_all(q, values)

        return results

class BaseViewLogID(BaseViewLog):
    id: int
