from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel
from databases import Database
from pypika import Field, Parameter, PostgreSQLQuery, Table, functions as fn
from typing import Mapping, Literal

from app.exceptions import base as base_exceptions

class BaseSearchLog(ConfigModel):
    user_id: int
    question: str

class DBSearchLog(DBCoreModel, BaseSearchLog):
    class Meta:
        table_name: str = "search_logs"

    @classmethod
    async def get_analytics(
        cls,
        sql_driver: Database,
        module_id: int | None = None,
        section_name: str | None = None,
        timeframe: Literal['1_year','6_months','1_month'] | None = None,
        per_page: int = 10,
        page: int = 1,
        download: bool = False,
        sort_by: str | None = None,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ):
        q = """
            SELECT count(vl.id) as click_through, vl.section_id as section_id, s.name as section_name, s.type as type, m.name as module_name, m.id as module_id
            FROM view_logs vl
            LEFT JOIN sections s ON vl.section_id = s.id
            LEFT JOIN modules m ON m.id = s.module_id
            WHERE vl.is_searched = :flag and s.deleted_at is NULL
        """

        values = {"flag": True}

        if module_id:
            q += " AND m.id = :module_id"
            values["module_id"] = module_id

        if section_name:
            q += " AND m.name ILIKE :section_name"
            values["section_name"] = f"%{section_name}%"

        if timeframe:
            if timeframe == '1_year':
                q += " AND sl.created_at >= NOW() - INTERVAL '1 year'"
            elif timeframe == '6_months':
                q += " AND sl.created_at >= NOW() - INTERVAL '6 months'"
            elif timeframe == '1_month':
                q += " AND sl.created_at >= NOW() - INTERVAL '1 month'"

        q += " GROUP BY vl.section_id, s.name, s.type, m.name, m.id"

        if sort_by:
            if sort_by == 'click_through':
                q += " ORDER BY click_through DESC NULLS LAST"
            elif sort_by == 'module_name':
                q += " ORDER BY m.name ASC"
            elif sort_by == 'section_name':
                q += " ORDER BY s.name ASC"
            elif sort_by == 'section_id':
                q += " ORDER BY vl.section_id ASC"
            elif sort_by == 'module_id':
                q += " ORDER BY m.id ASC"

        results: list[Mapping] = await sql_driver.fetch_all(q, values)
        return results
    
    @classmethod
    async def get_count(
        cls,
        sql_driver: Database,
        per_page: int = 10,
        page: int = 1,
        timeframe: Literal['1_year','6_months','1_month'] | None = None,
        sort_by: str | None = None,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ):
        q = """
            SELECT count(sl.id) as searches, sl.question as question
            FROM search_logs sl
            
        """


        if timeframe:
            if timeframe == '1_year':
                q += " WHERE sl.created_at >= NOW() - INTERVAL '1 year'"
            elif timeframe == '6_months':
                q += " WHERE sl.created_at >= NOW() - INTERVAL '6 months'"
            elif timeframe == '1_month':
                q += " WHERE sl.created_at >= NOW() - INTERVAL '1 month'"


        q+= """ GROUP BY question"""

        if sort_by:
            if sort_by == 'searches':
                q += " ORDER BY searches DESC NULLS LAST"
            elif sort_by == 'question':
                q += " ORDER BY question ASC"

        results: list[Mapping] = await sql_driver.fetch_all(q)
        return results

class BaseSearchLogID(BaseSearchLog):
    id: int
