from databases import Database


class SQLDriver:
    server: Database = None


sql_driver: SQLDriver = SQLDriver()


async def get_sql_driver() -> Database:
    return sql_driver.server


def create_batch_insert_query(table_name: str, columns: list, values: list) -> str:
    s_columns = ", ".join(columns)
    s_values = "(" + "), (".join(map(str, values)) + ")"
    query = f"INSERT INTO {table_name} ({s_columns}) VALUES {s_values}"
    return query