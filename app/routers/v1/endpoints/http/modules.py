import logging
from fastapi import APIRouter, Depends
from databases import Database
from http import HTTPStatus
from app.exceptions import (
    base as base_exceptions,
    organisation as organisation_exceptions,
    module as module_exceptions,
)
from app.models.exception import CustomBaseException
from app.core.database.sql_driver import get_sql_driver
from app.services.dependencies import fetch_db_user_from_access_token
from app.models.user import DBUserBaseToken
from app.models.module import DBModule
from app.models.organisation import DBOrganisation
from app.models.section import DBSection
from app.schemas.v1.response import ModuleResponse, ModulesResponse, ModuleSectionCountResponse, ModuleSectionCount
from app.schemas.v1.request import ModuleRequest, ModuleUpdateRequest, ModuleRequest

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
    response_model=ModuleResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="creating module module",
    responses={
        **base_responses,
    },
)
async def create_module(
    request: ModuleRequest,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> ModuleResponse:
    try:
        if db_user_base_token.type not in  ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise module_exceptions.ModuleAccessException()
        new_module = DBModule(
            name=request.name,
            organisation_id=request.organisation_id
        )
        await new_module.save(sql_driver)
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", request.organisation_id, exc=organisation_exceptions.OrganisationNotFoundException)
        return ModuleResponse(
            module_id=new_module.id,
            module_name=new_module.name,
            organisation_id=new_module.organisation_id,
            organisation_name=db_organisation.name
        )
    except Exception as e:
        logging.info(f"error while creating the module: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))



@router.get(
    "/",
    response_model=ModuleResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetching module by id",
    responses={
        **base_responses,
    },
)
async def fetching_module_by_id(
    id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> ModuleResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin', 'OrgSupervisor','OrgUser'):
            raise module_exceptions.ModuleAccessException()
        db_module = await DBModule.get_by(sql_driver, "id", id, exc=module_exceptions.ModuleNotFoundException)
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", db_module.organisation_id, exc=organisation_exceptions.OrganisationNotFoundException)
        return ModuleResponse(
            message= "fetched module successfully",
            module_id=db_module.id,
            module_name=db_module.name,
            organisation_id=db_module.organisation_id,
            organisation_name=db_organisation.name
        )
    except Exception as e:
        logging.info("error while fetching the module")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))



@router.patch(
    "/",
    response_model=ModuleResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="update module by id",
    responses={
        **base_responses,
    },
)
async def update_module(
    id: int,
    request: ModuleUpdateRequest,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> ModuleResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise module_exceptions.ModuleAccessException()
        db_module = await DBModule.get_by(sql_driver, "id", id, exc=module_exceptions.ModuleNotFoundException)
        module_fields = {
            field:value
            for field,value in request.dict().items()
            if field in ["name", "organisation_id"] and value is not None
        }
        db_organisation_check = await DBOrganisation.get_by(sql_driver, "id", module_fields['organisation_id'], exc=organisation_exceptions.OrganisationNotFoundException)
        if module_fields:
            await db_module.update(sql_driver, **module_fields)
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", db_module.organisation_id, exc=organisation_exceptions.OrganisationNotFoundException)
        return ModuleResponse(
            message="module updated successfully",
            module_id=db_module.id,
            module_name=db_module.name,
            organisation_id=db_organisation.id,
            organisation_name=db_organisation.name
        )
    except Exception as e:
        logging.info("error while updating the module")
        if isinstance (e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.delete(
    "/",
    response_model=ModuleResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="delete module by id",
    responses={
        **base_responses,
    },
)
async def delete_module(
    id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> ModuleResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise module_exceptions.ModuleAccessException()
        db_section = await DBSection.get_by(sql_driver, "module_id", id, bypass_exc=True)
        if db_section:
            raise module_exceptions.CannotDeleteModuleException()
        db_module = await DBModule.get_by(sql_driver, "id", id, exc=module_exceptions.ModuleNotFoundException)
        await db_module.soft_delete(sql_driver)
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", db_module.organisation_id, exc=organisation_exceptions.OrganisationNotFoundException)
        return ModuleResponse(
            message="Deleted module",
            module_id=db_module.id,
            module_name=db_module.name,
            organiosation_id=db_module.organisation_id,
            organisation_name=db_organisation.name
        )
    except Exception as e:
        logging.info("error while deleting the module")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

@router.get(
    "/count",
    response_model=ModuleSectionCountResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="module sections count",
    responses={
        **base_responses,
    },
)
async def module_sections_count(
    per_page: int = 10,
    page: int = 1,
    module_name: str = None,
    sorted_by: str = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> ModuleSectionCountResponse:
    try:
        if db_user_base_token.type not in ('BKLSuperAdmin'):
            raise module_exceptions.ModuleAccessException()        
        query = """
            SELECT COALESCE(COUNT(s.id),0) as sections, m.id as module_id, m.name as module_name
            FROM modules m
            LEFT JOIN sections s ON s.module_id = m.id and s.deleted_at IS NULL
            WHERE m.deleted_at IS NULL
        """
        values={}
        if module_name:
            query += " m.name = :module_name"
            values["module_name"] = module_name

        query += " GROUP BY s.module_id, m.id, m.name"
        if sorted_by:
            if sorted_by=='module':
                query+= " order by m.name"
            elif sorted_by=="section":
                query += " order by sections"
        query += " LIMIT :limit OFFSET :offset"
        values["limit"] = int(per_page)
        values["offset"] = (int(page) - 1) * int(per_page)

        results = await sql_driver.fetch_all(query, values)
        print(results)

        return ModuleSectionCountResponse(
            modules=[ModuleSectionCount(
            module_id= row["module_id"],
            module_name= row["module_name"],
            section_count= row["sections"]) for row in results])

    except Exception as e:
        logging.info("error while fetching the module sections count")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


## EXTRA ENDPOINTS

@router.get(
    "/{organisation_id}",
    response_model=ModulesResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetching modules by oprganisation id",
    responses={
        **base_responses,
    },
)
async def fetch_module_by_orgId(
    organisation_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> ModulesResponse:
    try:
        db_module = await DBModule.get_all_by(sql_driver, "organisation_id", organisation_id, bypass_exc=True)
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", organisation_id, exc=organisation_exceptions.OrganisationNotFoundException)
        return ModulesResponse(
            organisation_id=db_organisation.id,
            organisation_name=db_organisation.name,
            modules=[ModuleResponse(
                module_id=record.id,
                module_name=record.name)
                for record in db_module])
    except Exception as e:
        logging.info("error while fetching modules by organisation id")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

    
