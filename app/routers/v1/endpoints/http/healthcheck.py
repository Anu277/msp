from fastapi import APIRouter
from starlette.status import HTTP_200_OK

router: APIRouter = APIRouter()


@router.get(
    "/",
    status_code=HTTP_200_OK,
    name="debug",
)
async def ping():
    return {"message": "ping"}