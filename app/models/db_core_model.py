from __future__ import annotations

from datetime import datetime
from typing import Mapping

from asyncpg import Record
from databases import Database
from pydantic import BaseModel
from pymysql import Error as PGError
from pymysql.constants.ER import DUP_ENTRY
from pymysql.err import IntegrityError
from pypika import Field, Parameter, PostgreSQLQuery, Table
from datetime import datetime
from asyncpg.exceptions import  PostgresError as PGError
from asyncpg.exceptions import UniqueViolationError

from app.exceptions import base as base_exceptions


class DBCoreModel(BaseModel):
    id: int | None = None
    deleted_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def __init__(self, **data):
        super().__init__(**data)
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if self.updated_at is None:
            self.updated_at = datetime.utcnow()

    @classmethod
    async def get_all(
        cls,
        sql_driver: Database,
        per_page: int | None = None,
        page: int | None = None,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ) -> list[DBCoreModel]:
        table: Table = Table(cls.Meta.table_name)
        query = (
            PostgreSQLQuery.from_(table).select("*").where(table.deleted_at.isnull())
        )

        if per_page and page:
            query = query.limit(per_page).offset((page - 1) * per_page)

        results: list[Record] = await sql_driver.fetch_all(query.get_sql())

        if not results:
            if bypass_exc:
                return []
            raise exc or base_exceptions.UnprocessableEntityException(
                detail=f"No {cls.Meta.table_name} found"
            )

        return [cls(**result) for result in results]

    @classmethod
    async def get_all_by(
        cls,
        sql_driver: Database,
        column_reflection_name: str,
        reflection_value: str | int,
        per_page: int | None = None,
        page: int | None = None,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ) -> list[DBCoreModel]:
        table: Table = Table(cls.Meta.table_name)
        query = (
            PostgreSQLQuery.from_(table)
            .select("*")
            .where(
                getattr(table, column_reflection_name)
                == Parameter(f":{column_reflection_name}")
            )
            .where(table.deleted_at.isnull())
        )

        if per_page and page:
            query = query.limit(per_page).offset((page - 1) * per_page)

        values = {column_reflection_name: reflection_value}

        results: list[Record] = await sql_driver.fetch_all(query.get_sql(), values)

        if not results:
            if bypass_exc:
                return []
            raise exc or base_exceptions.UnprocessableEntityException(
                detail=f"No {cls.Meta.table_name} found"
            )

        return [cls(**result) for result in results]

    @classmethod
    async def get_by(
        cls,
        sql_driver: Database,
        column_reflection_name: str,
        reflection_value: str | int,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ) -> DBCoreModel | None:
        table: Table = Table(cls.Meta.table_name)
        query = (
            PostgreSQLQuery.from_(table)
            .select("*")
            .where(
                getattr(table, column_reflection_name)
                == Parameter(f":{column_reflection_name}")
            )
            .where(table.deleted_at.isnull())
        )
        values = {column_reflection_name: reflection_value}

        result: Record = await sql_driver.fetch_one(query.get_sql(), values)
        if not result:
            if bypass_exc:
                return None
            raise exc or base_exceptions.UnprocessableEntityException(
                detail=f"No {cls.Meta.table_name} found"
            )

        return cls(**result)

    @classmethod
    async def get_all_in(
        cls,
        sql_driver: Database,
        column_reflection_name: str,
        reflection_values: list[str] | list[int],
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ) -> list[DBCoreModel]:
        table: Table = Table(cls.Meta.table_name)
        query = (
            PostgreSQLQuery.from_(table)
            .select("*")
            .where(getattr(table, column_reflection_name).isin(reflection_values))
            .where(table.deleted_at.isnull())
        )

        results: list[Record] = await sql_driver.fetch_all(query.get_sql())
        if not results:
            if bypass_exc:
                return []
            raise exc or base_exceptions.UnprocessableEntityException(
                detail=f"No {cls.Meta.table_name} found"
            )

        return [cls(**result) for result in results]

    @classmethod
    async def like(
        cls,
        sql_driver: Database,
        column_reflection_name: str,
        reflection_value: str | int,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ) -> list[DBCoreModel]:
        table: Table = Table(cls.Meta.table_name)
        query = (
            PostgreSQLQuery.from_(table)
            .select("*")
            .where(
                getattr(table, column_reflection_name).like(
                    Parameter(f":{column_reflection_name}")
                )
            )
        )

        values = {column_reflection_name: reflection_value}

        results: list[Record] = await sql_driver.fetch_all(query.get_sql(), values)

        if not results:
            if bypass_exc:
                return []
            raise exc or base_exceptions.UnprocessableEntityException(
                detail=f"No {cls.Meta.table_name} found"
            )

        return [cls(**result) for result in results]

    async def save(
        self,
        sql_driver: Database,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ) -> DBCoreModel | None:
        async with sql_driver.transaction():
            table: Table = Table(self.Meta.table_name)
            filled_keys: list[str] = [
                key for key, value in self.dict().items() if value is not None
            ]
            values: dict = {key: getattr(self, key) for key in filled_keys}
            reflection_columns: list[Field] = [
                getattr(table, key) for key in filled_keys
            ]
            reflection_parameters: list[Parameter] = [
                Parameter(f":{key}") for key in filled_keys
            ]

            query = (
                PostgreSQLQuery.into(table)
                .columns(reflection_columns)
                .insert(reflection_parameters)
                .returning(table.id)
            )

            try:
                row_id: int = await sql_driver.execute(query.get_sql(), values)
                self.id = row_id
                return self
            except UniqueViolationError as pgError:
                constraint_name = pgError.constraint_name
                if constraint_name == 'users_email_key':
                    raise base_exceptions.DuplicateResourceException(detail="Email already exists.")
                elif constraint_name == 'uq_users_mobile_number':
                    raise base_exceptions.DuplicateResourceException(detail="Mobile number already exists.")
                else:
                    raise base_exceptions.CustomBaseException(
                        detail=f"Unique constraint violated: {constraint_name or 'unknown constraint'}."
                    )
            except Exception as exc:
                raise base_exceptions.CustomBaseException(
                    detail="An error occurred during the database operation."
                ) from exc
                
                


    async def update(
    self,
    sql_driver: Database,
    bypass_exc: bool = False,
    exc: base_exceptions.CustomBaseException | None = None,
    **update_fields,
) -> DBCoreModel | None:
        async with sql_driver.transaction():
            for key, value in update_fields.items():
                setattr(self, key, value)
            self.updated_at = datetime.utcnow()

            table: Table = Table(self.Meta.table_name)

            values: dict = {key: getattr(self, key) for key in self.dict().keys()}

            query = (
                PostgreSQLQuery.update(table)
                .where(table.id == Parameter(":id"))
                .where(table.deleted_at.isnull())
            )
            for key in values.keys():
                query = query.set(getattr(table, key), Parameter(f":{key}"))
            print(query)
            try:
                await sql_driver.execute(query.get_sql(), values)
                return self
            except IntegrityError as ignoredException:
                code, msg = ignoredException.args
                if code == DUP_ENTRY:
                    if bypass_exc:
                        return None
                    raise exc or base_exceptions.DuplicateResourceException(detail=msg)
            except PGError as pgError:
                print(pgError.args[0])
                raise base_exceptions.CustomBaseException(detail=pgError.args[0])

    
    async def soft_delete(self, sql_driver: Database) -> DBCoreModel | None:
        async with sql_driver.transaction():
            table: Table = Table(self.Meta.table_name)
            query = (
                PostgreSQLQuery.update(table)
                .where(table.id == Parameter(f":id"))
                .where(table.deleted_at.isnull())
                .set(table.deleted_at, Parameter(f":deleted_at"))
            )
            values = {
                "id": self.id,
                "deleted_at": datetime.utcnow(),
            }

            try:
                await sql_driver.execute(query.get_sql(), values)
                return self
            except PGError as pgError:
                raise base_exceptions.CustomBaseException(detail=pgError.args[1])

    async def delete(self, sql_driver: Database) -> DBCoreModel | None:
        async with sql_driver.transaction():
            table: Table = Table(self.Meta.table_name)
            query = (
                PostgreSQLQuery.from_(table)
                .delete()
                .where(table.id == Parameter(f":id"))
            )

            values = {
                "id": self.id,
            }

            try:
                await sql_driver.execute(query.get_sql(), values)
                return self
            except PGError as pgError:
                raise base_exceptions.CustomBaseException(detail=pgError.args[1])
            
    
    @classmethod
    async def get_by_filter(
        cls,
        sql_driver: Database,
        column1: str,
        value1: str | int,
        column2: str,
        value2: str | int,
        bypass_exc: bool = False,
        exc: base_exceptions.CustomBaseException | None = None,
    ) -> DBCoreModel | None:
        table: Table = Table(cls.Meta.table_name)
        query = (
            PostgreSQLQuery.from_(table)
            .select("*")
            .where(getattr(table, column1) == Parameter(f":{column1}"))
            .where(getattr(table, column2) == Parameter(f":{column2}"))
            .where(table.deleted_at.isnull())
        )
        values = {
            column1: value1,
            column2: value2,
        }

        result: Record = await sql_driver.fetch_one(query.get_sql(), values)
        if not result:
            if bypass_exc:
                return None
            raise exc or base_exceptions.UnprocessableEntityException(
                detail=f"No {cls.Meta.table_name} found"
            )

        return cls(**result)

                
