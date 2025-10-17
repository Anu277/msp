from __future__ import annotations

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

from asyncpg import Record
from databases import Database
from pypika import Field, Parameter, PostgreSQLQuery, Table, functions as fn
from typing import Mapping
from datetime import datetime

from app.exceptions import base as base_exceptions
from app.services.utils import SentenceTransformerService
class BaseSection(ConfigModel):
    name: str
    description: str
    tags: str
    module_id: int
    order: int
    type: str
    

class DBSection(DBCoreModel, BaseSection):
    class Meta:
        table_name: str = "sections"
        sentenceTransformerService = SentenceTransformerService().get_sentence_transformer()

    @classmethod
    def get_sentence_transformer(cls):
        """Returns the SentenceTransformerService instance."""
        return cls.Meta.sentenceTransformerService

    @classmethod
    async def search_by(
        cls,
        sql_driver: Database,
        user_id: int,
        query: str,
        per_page: int = 10,
        page: int = 1,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ):
        
        embedding = cls.get_sentence_transformer().encode(
            query,
        ).tolist()

        q = f"""
            SELECT s.id AS id, s.name AS name, s.description AS description, s.tags AS tags, s.module_id AS module_id, s."order" AS "order", s.type AS type, m.name AS module_name, 
            COUNT(vl.id) AS views,
            (1 - (s.embedding <=> :embedding)) AS score, 
            COALESCE(ual.progress, 0) AS progress,
            CASE 
                WHEN ual.progress = 100 THEN true
                ELSE false
            END AS is_complete
            FROM sections s
            LEFT JOIN modules m
                ON m.id = s.module_id
            LEFT JOIN user_activity_logs ual 
                ON ual.section_id = s.id AND ual.user_id = :user_id
            LEFT JOIN view_logs vl 
                ON vl.section_id = s.id AND vl.user_id = :user_id
            WHERE s.deleted_at IS NULL AND s.type= :type AND (1 - (s.embedding <=> :embedding)) >= :threshold
            GROUP BY 
                s.id, s.name, s.description, s.tags, s.module_id, s."order", s.type,
                m.name, ual.progress
            ORDER BY score DESC NULLS LAST
        """
        if per_page and page:
            q+= "LIMIT :per_page OFFSET :offset"
        

        values = {"per_page": int(per_page), "offset":(int(page) - 1) * int(per_page), "embedding": str(embedding), "type": "learning", "user_id": user_id, "threshold": 0.1}

        results: list[Mapping] = await sql_driver.fetch_all(q,values)

        if not results:
            if bypass_exc:
                return []
            raise exc or base_exceptions.NotFoundException(
                detail="No results found",
            )

        return [BaseSectionID(**result) for result in results]
    
    @classmethod
    async def filter_all_by(
        cls,
        sql_driver: Database,
        user_id: int,
        role_id: int,
        is_complete: bool | None = None,  
        module_id: int | None = None,
        section_name: str | None = None,
        type: str | None = None,
        sort_by: str | None = None,
        per_page: int = 10,
        page: int = 1,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ):

        q = """
            SELECT 
            s.id AS id, 
            s.name AS name, 
            s.description AS description, 
            s.tags AS tags, 
            s.module_id AS module_id, 
            s."order" AS "order", 
            s.type AS type,
            m.name AS module_name,
            COALESCE(ual.progress, 0) AS progress,
            COUNT(vl.id) AS views,
            CASE 
                WHEN ual.progress = 100 THEN true
                ELSE false
            END AS is_complete,
            CASE 
                WHEN ual.progress = 100 THEN ual.updated_at
                ELSE NULL
            END AS completed_on,
            CASE 
                WHEN uf.section_id IS NOT NULL THEN true
                ELSE false
            END AS is_favorite,
            CASE 
                WHEN ual.progress < 100 THEN true
                ELSE false
            END AS button_label
        FROM sections s
        JOIN user_module_assignments uma
            ON uma.org_user_role_id = :role_id AND uma.section_id = s.id
        LEFT JOIN user_activity_logs ual 
            ON ual.section_id = s.id AND ual.user_id = :user_id
        LEFT JOIN modules m
            ON m.id = s.module_id
        LEFT JOIN user_favorites uf
            ON uf.user_id = :user_id AND uf.section_id = s.id
        LEFT JOIN view_logs vl 
            ON vl.section_id = s.id AND vl.user_id = :user_id
        WHERE s.deleted_at IS NULL AND uma.deleted_at IS NULL
        """

        if is_complete == True:
            q += " AND ual.progress = 100"
        elif is_complete == False:
            q += " AND (ual.progress < 100 OR ual.progress IS NULL)"

        if module_id:
            q += " AND s.module_id = :module_id"
        if section_name:
            q += " AND s.name ILIKE :section_name"
        if type:
            q += " AND s.type = :type"

        q += """
            GROUP BY 
                s.id, s.name, s.description, s.tags, s.module_id, s."order", s.type,
                m.name, ual.progress, ual.updated_at, uf.section_id
        """

        # Sorting logic
        if sort_by:
            if sort_by == "module_name":
                q += " ORDER BY m.name ASC"
            elif sort_by == "section_name":
                q += " ORDER BY s.name ASC"
            elif sort_by == "type":
                q += " ORDER BY s.type ASC"
            elif sort_by == "order":
                q += " ORDER BY s.order ASC"
            elif sort_by == 'views':
                q += " ORDER BY views DESC"
            elif sort_by == 'progress':
                q += " ORDER BY progress DESC"
        else:
            # Default sorting: partially complete first, then incomplete, then complete
            q += """
                ORDER BY 
                    CASE 
                        WHEN ual.progress IS NULL THEN 1
                        WHEN ual.progress < 100 THEN 2
                        WHEN ual.progress = 100 THEN 3
                    END ASC,
                    s.module_id ASC, 
                    s.name ASC
            """

        # Add values to the dictionary only if they are not None
        values = {
            "user_id": user_id,
            "role_id": role_id,
            **({"module_id": module_id} if module_id is not None else {}),
            **({"section_name": f"%{section_name}%"} if section_name is not None else {}),
            **({"type": type} if type is not None else {})
        }

        results: list[Record] = await sql_driver.fetch_all(q, values)

        return [BaseSectionSearch(**result) for result in results]
    
    @classmethod
    async def filter_by(
        cls,
        sql_driver: Database,
        user_id: int,
        is_complete: bool | None = None,  
        module_id: int | None = None,
        section_name: str | None = None,
        type: str | None = None,
        sort_by: str | None = None,
        per_page: int = 10,
        page: int = 1,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ):

        q = """
        SELECT 
            s.id AS id, 
            s.name AS name, 
            s.description AS description, 
            s.tags AS tags, 
            s.module_id AS module_id, 
            s."order" AS "order", 
            s.type AS type,
            m.name AS module_name,
            COALESCE(ual.progress, 0) AS progress,
            COUNT(vl.id) AS views,
            CASE 
                WHEN s.type = 'learning' THEN v.transcript
                ELSE NULL
            END AS transcript,
            CASE 
                WHEN ual.progress = 100 THEN true
                ELSE false
            END AS is_complete,
            CASE 
                WHEN ual.progress = 100 THEN ual.updated_at
                ELSE NULL
            END AS completed_on,
            CASE 
                WHEN uf.section_id IS NOT NULL THEN true
                ELSE false
            END AS is_favorite
        FROM sections s
        LEFT JOIN learnings l
            ON l.section_id = s.id
        LEFT JOIN learning_videos lv 
            ON lv.learning_id = l.id
        LEFT JOIN videos v
            ON lv.video_id = v.id
        LEFT JOIN user_activity_logs ual 
            ON ual.section_id = s.id AND ual.user_id = :user_id
        LEFT JOIN modules m
            ON m.id = s.module_id
        LEFT JOIN user_favorites uf
            ON uf.user_id = :user_id AND uf.section_id = s.id
        LEFT JOIN view_logs vl 
            ON vl.section_id = s.id AND vl.user_id = :user_id
        WHERE s.deleted_at IS NULL
        """

        if is_complete == True:
            q += " AND ual.progress = 100"
        elif is_complete == False:
            q += " AND (ual.progress < 100 OR ual.progress IS NULL)"

        if module_id:
            q += " AND s.module_id = :module_id"
        if section_name:
            q += " AND s.name ILIKE :section_name"
        if type:
            q += " AND s.type = :type"

        q += """
            GROUP BY 
                s.id, s.name, s.description, s.tags, s.module_id, s."order", s.type,
                m.name, ual.progress, ual.updated_at, uf.section_id, v.transcript
        """

        # Sorting logic
        if sort_by:
            if sort_by == "module_name":
                q += " ORDER BY m.name ASC"
            elif sort_by == "section_name":
                q += " ORDER BY s.name ASC"
            elif sort_by == "section_id":
                q += " ORDER BY s.id ASC"
            elif sort_by == "type":
                q += " ORDER BY s.type ASC"
            elif sort_by == "order":
                q += " ORDER BY s.order ASC"
        else:
            # Default sorting: partially complete first, then incomplete, then complete
            q += """
                ORDER BY 
                    CASE 
                        WHEN ual.progress IS NULL THEN 1
                        WHEN ual.progress < 100 THEN 2
                        WHEN ual.progress = 100 THEN 3
                    END ASC,
                    s.module_id ASC, 
                    s.name ASC
            """

        if per_page and page:
            q += " LIMIT :per_page OFFSET :offset"

        # Add values to the dictionary only if they are not None
        values = {
            "user_id": user_id,
            **({"module_id": module_id} if module_id is not None else {}),
            **({"section_name": f"%{section_name}%"} if section_name is not None else {}),
            **({"type": type} if type is not None else {}),
            **({"per_page": int(per_page)} if per_page is not None else {}),
            **({"offset": (int(page) - 1) * int(per_page)} if per_page and page else {}),
        }

        results: list[Record] = await sql_driver.fetch_all(q, values)

        return [BaseSectionSearch(**result) for result in results]
    
    @classmethod
    async def insert_section(
        cls,
        sql_driver: Database,
        section: BaseSection,
        order: int,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ):
        
        embedding = cls.get_sentence_transformer().encode(
            """
            {name} {description} {tags}
            """
            .format(
                name=section.name,
                description=section.description,
                tags=section.tags
            ),
        ).tolist()
        

        q = """
            INSERT INTO sections (name, description, tags, module_id, type, "order", embedding)
            VALUES (:name, :description, :tags, :module_id, :type, :order, :embedding)
            RETURNING *;
        """

        values = {
            "name": section.name,
            "description": section.description,
            "tags": section.tags,
            "module_id": section.module_id,
            "type": section.type,
            "order": order,
            "embedding": str(embedding),
        }
        result: Record = await sql_driver.execute(q, values)

        if not result:
            if bypass_exc:
                return None
            raise exc or base_exceptions.NotFoundException(
                detail="Section not craeated",
            )
        
        return result


class BaseSectionEmbedding(BaseSection):
    embedding: list
class BaseSectionID(BaseSection):
    module_name: str 
    views: int | None = None
    is_complete: bool | None = None 
    type: str | None = None
    id: int

class BaseSectionSearch(BaseSectionID):
    button_label: bool | None = None
    is_complete: bool
    is_favorite: bool
    completed_on: datetime | None = None
    module_name: str
    progress: int
    views: int
    transcript: str | None = None