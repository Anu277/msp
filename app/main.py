import asyncio
import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.services.cron_jobs import flag_users, remove_logs

from app.core.config import CustomFormatter, settings
from app.core.database.sql_driver_handler import (
    connect_to_sql_driver,
    disconnect_from_sql_driver,
)
from app.core.errors import (
    http_exception_handler,
    internal_server_error_handler,
    not_found_error_handler,
    validation_exception_handler,
)
from app.routers.v1.http_router import HTTP_API_V1, http_router

rootLogger = logging.getLogger()
consoleHandler = logging.StreamHandler()
consoleHandler.setFormatter(CustomFormatter())
rootLogger.addHandler(consoleHandler)
rootLogger.setLevel(logging.DEBUG)

# FastAPI app
app: FastAPI = FastAPI(title=settings.APP_NAME, openapi_url="/api/v1/openapi.json")

# CORS - Set all CORS enabled origins
logging.info("Set all CORS enabled origins")
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


async def app_startup():
    await asyncio.gather(connect_to_sql_driver())


async def app_shutdown():
    await asyncio.gather(disconnect_from_sql_driver())

# App Events
app.add_event_handler("startup", app_startup)
app.add_event_handler("shutdown", app_shutdown)

async def startup_event():
    scheduler = AsyncIOScheduler()
    scheduler.add_job(flag_users, "cron", hour=0, minute=0)
    scheduler.add_job(remove_logs, "cron", day_of_week="mon", hour=0, minute=0)
    scheduler.start()

# Cron Jobs
app.add_event_handler("startup", startup_event)

# Exception handlers
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(404, not_found_error_handler)
app.add_exception_handler(500, internal_server_error_handler)

# Routers
app.include_router(http_router, prefix=HTTP_API_V1)
