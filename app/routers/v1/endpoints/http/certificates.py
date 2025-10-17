import logging
from http import HTTPStatus
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from databases import Database
from app.core.database.sql_driver import get_sql_driver
from app.exceptions import (
    base as base_exceptions,
    user as user_exceptions,
    certificate as certificate_expections
)
from app.models.exception import CustomBaseException
from app.core.database.sql_driver import get_sql_driver
from app.services.dependencies import fetch_db_user_from_access_token
from app.models.user import DBUserBaseToken
from app.models.certificate import DBCertificates
from app.models.user import DBUser
from app.schemas.v1.response import CertificateResponse

router: APIRouter = APIRouter()

base_responses = {
    400: {
        "description": base_exceptions.BadRequestException.description,
        "model": CustomBaseException,
    },
    500: {
        "description": base_exceptions.InternalServerErrorException.description,
        "model": CustomBaseException,
    },
}


@router.post(
    "/",
    status_code=HTTPStatus.OK,
    name="add certificate",
    responses={
        **base_responses,
    }
)
async def add_certificate(
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
    sql_driver: Database = Depends(get_sql_driver)
):
    try:
        db_certificate = await DBCertificates.get_by(sql_driver, "user_id", db_user_base_token.id, bypass_exc=True)
        if db_certificate:
            update_field = {"date_issued":datetime.now().date()}
            await db_certificate.update(sql_driver, **update_field)
        else:
            new_certificate = DBCertificates(
                user_id=db_user_base_token.id,
                date_issued=datetime.now().date()
            )
            await new_certificate.save(sql_driver)

        return "success"

    except Exception as e:
        logging.exception(f"error adding certificate: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.get(
    "/",
    status_code=HTTPStatus.OK,
    response_model=CertificateResponse,
    response_model_exclude_unset=True,
    name="fetch certificate record of that user",
    responses={
        **base_responses,
    }
)
async def fetch_certificate(
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
    sql_driver: Database = Depends(get_sql_driver)
):
    try:
        db_certificate = await DBCertificates.get_by(sql_driver, "user_id", db_user_base_token.id, exc=certificate_expections.NotFoundException)
        db_user = await DBUser.get_by(sql_driver, "id", db_user_base_token.id, exc=user_exceptions.UserNotFoundException)
        return CertificateResponse(
            first_name=db_user.first_name,
            last_name=db_user.last_name,
            date=db_certificate.date_issued
        )

    except Exception as e:
        logging.exception(f"error fetching certificate: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
        
