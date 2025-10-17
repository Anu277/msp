from fastapi import APIRouter

from app.routers.v1.endpoints.http import (
    healthcheck,
    certificates,
    sections,
    users,
    organisations,
    departments,
    searches,
    videos,
    modules,
    activities,
    user_details,
)
http_router: APIRouter = APIRouter()
HTTP_API_V1: str = "/api/v1"

http_router.include_router(healthcheck.router, prefix="/hc", tags=["Healthcheck"])
http_router.include_router(certificates.router, prefix="/certificates", tags=["Certificates"])
http_router.include_router(users.router, prefix="/users", tags=["Users"])
http_router.include_router(user_details.router, prefix="/auth", tags=["Auth"])
http_router.include_router(organisations.router, prefix="/organisations", tags=["Organisations"])
http_router.include_router(departments.router, prefix="/departments", tags=["Departments"])
http_router.include_router(sections.router, prefix="/section", tags=["Sections"])
http_router.include_router(modules.router, prefix="/modules", tags=["Modules"])
http_router.include_router(searches.router, prefix="/search", tags=["Searches"])
http_router.include_router(videos.router, prefix="/videos", tags=["Videos"])
http_router.include_router(activities.router, prefix="/activity", tags=["Activities"])