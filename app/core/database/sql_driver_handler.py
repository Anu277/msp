import logging

from databases import Database

from app.core.config import settings
from app.core.database.sql_driver import sql_driver


async def connect_to_sql_driver():
    logging.info("Initializing SQL driver...")
    sql_driver.server = Database(
        url=settings.SQL_URL,
        min_size=settings.SQL_MIN_SIZE,
        max_size=settings.SQL_MAX_SIZE,
    )
    await sql_driver.server.connect()
    logging.info("SQL driver initialized.")


async def disconnect_from_sql_driver():
    logging.info("Closing SQL driver...")
    await sql_driver.server.disconnect()
    logging.info("SQL driver closed.")
