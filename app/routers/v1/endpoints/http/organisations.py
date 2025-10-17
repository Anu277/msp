import logging
from fastapi import APIRouter, Depends
from datetime import datetime
from databases import Database
from http import HTTPStatus
from app.exceptions import (
    base as base_exceptions,
    organisation as organisation_exceptions,
)
from app.models.exception import CustomBaseException
from app.core.database.sql_driver import get_sql_driver
from app.services.dependencies import fetch_db_user_from_access_token
from app.models.user import DBUserBaseToken
from app.schemas.v1.response import OrganisationResponse
from app.schemas.v1.request import OrganisationRequest, OrganisationUpdateRequest
from app.models.organisation import DBOrganisation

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

router: APIRouter = APIRouter()

@router.post(
    "/",
    response_model=OrganisationResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="creating organisation",
    responses={
        **base_responses,
        409: {
            "description": organisation_exceptions.DuplicateNameException.description,
            "model": CustomBaseException,
        },
    },
)
async def create_organisation(
    request: OrganisationRequest,
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
    sql_driver: Database = Depends(get_sql_driver),
) -> OrganisationResponse:
    try:
        if db_user_base_token.type not in ('BKLSuperAdmin'):
            raise organisation_exceptions.OrganisationAccessException()
        new_organisation = DBOrganisation(
            name=request.name,
            popup_interval_seconds=request.popup_interval_seconds
        )
        await new_organisation.save(sql_driver, exc=organisation_exceptions.DuplicateNameException())
        return OrganisationResponse(message="created organisation",organisation_id=new_organisation.id, 
                                    name=new_organisation.name, popup_interval_seconds=new_organisation.popup_interval_seconds)
    
    except Exception as e:
        logging.exception(f"create organisation error: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.get(
    "/",
    response_model=OrganisationResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetch organisation by id",
    responses={
        **base_responses,
    },
)
async def fetch_organisation(
    id: int,
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
    sql_driver: Database = Depends(get_sql_driver),
) -> OrganisationResponse:
    try:
        if db_user_base_token.type not in ('BKLSuperAdmin'):
            raise organisation_exceptions.OrganisationAccessException()
        record = await DBOrganisation.get_by(sql_driver, 'id', id, exc=organisation_exceptions.OrganisationNotFoundException)
        return OrganisationResponse(
            message="fetched organisation successfully",
            organisation_id=record.id,
            name = record.name,
            popup_interval_seconds = record.popup_interval_seconds
        )
    except Exception as e:
        logging.exception(f"fetching organisation by id: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    
@router.patch(
    "/",
    response_model=OrganisationResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="update the organisation name by id",
    responses={
        **base_responses,
    },
)
async def update_organisation(
    id: int,
    request:OrganisationUpdateRequest,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> OrganisationResponse:
    try:
        if db_user_base_token.type not in ('BKLSuperAdmin'):
            raise organisation_exceptions.OrganisationAccessException()
        
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", id, exc=organisation_exceptions.OrganisationNotFoundException)
        organisation_feilds = {
                field: value
                for field, value in request.dict().items()
                if field in ["name", "popup_interval_seconds"] and value is not None
            }
        if organisation_feilds:
            await db_organisation.update(sql_driver, **organisation_feilds)

        return OrganisationResponse(
            message="updated organisation successfully",
            organisation_id=db_organisation.id,
            name = db_organisation.name,
            popup_interval_seconds = db_organisation.popup_interval_seconds
        )
    
    except Exception as e:
        logging.exception(f"error in updating organisation: {e} ")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

@router.delete(
    "/",
    response_model=OrganisationResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="delete the organisation by id",
    responses={
        **base_responses,
    },
)
async def delete_organisation(
    id:int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> OrganisationResponse:
    try:
        if db_user_base_token.type not in ('BKLSuperAdmin'):
            raise organisation_exceptions.OrganisationAccessException()
        
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", id, exc=organisation_exceptions.OrganisationNotFoundException)
        await db_organisation.soft_delete(sql_driver)

        return OrganisationResponse(
            message="deleted organisation successfully",
            organisation_id=db_organisation.id,
            name = db_organisation.name,
            popup_interval_seconds = db_organisation.popup_interval_seconds
        )
    
    except Exception as e:
        logging.exception(f"error in deleting organisation {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    

