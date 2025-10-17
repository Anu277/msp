import logging
from fastapi import APIRouter, Depends
from databases import Database
from http import HTTPStatus
from app.exceptions import (
    base as base_exceptions,
    department as department_expections,
    organisation as organisation_exceptions,
)
from app.models.exception import CustomBaseException
from app.core.database.sql_driver import get_sql_driver
from app.services.dependencies import fetch_db_user_from_access_token
from app.models.user import DBUserBaseToken
from app.models.organisation import DBOrganisation
from app.schemas.v1.response import DepartmentResponse, DepartmentsResponse
from app.schemas.v1.request import DepartmentRequest, DepartmentUpdateRequest
from app.models.department import DBDepartment

base_responses ={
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
    response_model=DepartmentResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="creating department",
    responses = {
        **base_responses,
        409: {
            "description": department_expections.DuplicateNameException.description,
            "model": CustomBaseException,
        },
    },
)
async def create_department(
    request: DepartmentRequest,
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
    sql_driver: Database = Depends(get_sql_driver),
) -> DepartmentResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise department_expections.DepartmentAccessException()
        new_department = DBDepartment(
            name=request.name,
            organisation_id=request.organisation_id
        )
        await new_department.save(sql_driver)
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", request.organisation_id, exc=organisation_exceptions.OrganisationNotFoundException)
        return DepartmentResponse(
            message= "created department successfully",
            department_id=new_department.id,
            department_name=new_department.name,
            organisation_id=new_department.organisation_id,
            organisation_name=db_organisation.name
        )
    except Exception as e:
        logging.info("error while creating department record")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

    
@router.get(
    "/",
    response_model=DepartmentResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetch department by id",
    responses={
        **base_responses,
    },
)
async def fetch_department_by_id(
    organisation_id: int,
    id: int,
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
    sql_driver: Database = Depends(get_sql_driver),
) -> DepartmentResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', "OrgAdmin", "OrgSupervisor"):
            raise department_expections.DepartmentAccessException()
        
        db_department = await DBDepartment.get_by(sql_driver, 'id', id, exc=department_expections.DepartmentNotFoundException)
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", organisation_id, exc=organisation_exceptions.OrganisationNotFoundException)
        return DepartmentResponse(
            message="fetched department successfully",
            department_id=id,
            department_name=db_department.name,
            organisation_id=db_department.organisation_id,
            organisation_name=db_organisation.name
        )
    except Exception as e:
        logging.info("error while fetching the department info")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.patch(
    "/",
    response_model=DepartmentResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="update department by id",
    responses={
        **base_responses,
    },
)
async def update_department(
    organisation_id: int,
    id:int,
    request: DepartmentUpdateRequest,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> DepartmentResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', "OrgAdmin"):
            raise department_expections.DepartmentAccessException()
        
        db_department= await DBDepartment.get_by(sql_driver, "id", id, exc=department_expections.DepartmentNotFoundException)
        department_fields = {
            field: value
            for field, value in request.dict().items()
            if field in ["name", "organisation_id"] and value is not None
        }
        if department_fields:
            await db_department.update(sql_driver, **department_fields)
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", db_department.organisation_id, exc=organisation_exceptions.OrganisationNotFoundException)
        return DepartmentResponse(
            message="Updated successfully",
            department_id=db_department.id,
            department_name=db_department.name,
            organisation_id=db_department.organisation_id,
            organisation_name=db_organisation.name
        )
    except Exception as e:
        logging.info("error while updating the department information")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.delete(
    "/",
    response_model=DepartmentResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="delete department by id",
    responses={
        **base_responses,
    },
)
async def delete_department(
    organisation_id: int,
    id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> DepartmentResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', "OrgAdmin"):
            raise department_expections.DepartmentAccessException()
        
        db_department = await DBDepartment.get_by(sql_driver, "id", id, exc=department_expections.DepartmentNotFoundException)
        await db_department.soft_delete(sql_driver)
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", db_department.organisation_id, exc=organisation_exceptions.OrganisationNotFoundException)
        return DepartmentResponse(
            message= "Deleted department successfully",
            department_id=db_department.id,
            department_name=db_department.name,
            organisation_id=db_department.organisation_id,
            organisation_name=db_organisation.name
        )
    except Exception as e:
        logging.info("error while deleting the department")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

    
@router.get(
    "/{organisation_id}",
    response_model=DepartmentsResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetching departments by organisation id",
    responses={
        **base_responses,
    },
)
async def fetch_departments_by_orgId(
    organisation_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> DepartmentsResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin', 'OrgSupervisor'):
            raise department_expections.DepartmentAccessException()
        
        db_department = await DBDepartment.get_all_by(sql_driver, "organisation_id", organisation_id, bypass_exc=True)
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", organisation_id, exc=organisation_exceptions.OrganisationNotFoundException)
        return DepartmentsResponse(
                            organisation_id=db_organisation.id,
                            organisation_name=db_organisation.name,
                            departments=[DepartmentResponse
                                        (department_id=record.id,
                                        department_name=record.name) 
                                        for record in db_department])
    except Exception as e:
        logging.info("error while fetching the departments by organisation id")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
