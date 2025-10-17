import logging
from http import HTTPStatus
from databases import Database
from fastapi import APIRouter, Depends
from app.core.database.sql_driver import get_sql_driver
from app.exceptions import (
    user as user_exceptions,
    base as base_exceptions,
    department as department_expections,
    organisation as organisation_exceptions,
    org_user_role as org_user_role_exceptions,
    section as section_exceptions,
    module as module_exceptions
)
from app.models.exception import CustomBaseException
from app.models.token import BaseToken
from app.models.user import DBUserBaseToken
from app.models.org_user_role import DBOrgUserRoles
from app.models.user import DBUser
from app.models.org_user import DBOrgUser
from app.models.org_supervisor import DBOrgSupervisor
from app.models.module import DBModule
from app.models.department import DBDepartment
from app.models.organisation import DBOrganisation
from app.models.user_module_assignment import DBUserModuleAssignment
from app.models.user_activity_log import DBUserActivityLog
from app.models.user_favorite import DBUserFavorites
from app.models.section import DBSection
from app.schemas.v1.request import (
   UserRoleAssignmentRequest,
)
from app.schemas.v1.response import UserRolesResponse
from app.schemas.v1.response import BaseRoleResponse, UsersPerRoleResponse, UserRoleAssignmentResponse, OrgUserResponse, UserRoleCountResponse, UserRoleCountResponse, UserRoleModulesResponse, OrgUsersResponse
from app.schemas.v1.response import UserFavoritesResponse, UserFavoriteResponse, UserFavoritesResponse
from app.services.dependencies import fetch_db_user_from_access_token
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

@router.patch(
    "/roles/assign",
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="select role while logging",
    responses={
        **base_responses,
    },
)
async def user_role_selection(
    role_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
):
    try:
        if db_user_base_token.type not in ('OrgUser', 'OrgSupervisor'):
            raise user_exceptions.UserAccessException()
        if db_user_base_token.type == 'OrgUser':
            user_role = await DBOrgUser.get_by(sql_driver, "user_id", db_user_base_token.id, bypass_exc=True)
            await user_role.update(sql_driver, org_user_role_id=role_id)
        elif db_user_base_token.type == 'OrgSupervisor':
            user_role = await DBOrgSupervisor.get_by(sql_driver, "user_id", db_user_base_token.id, bypass_exc=True)
            await user_role.update(sql_driver, org_user_role_id=role_id)
        return "selected successfully"
    except Exception as e:
        logging.exception("error while selecting user role")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.get(
    "/roles/count",
    response_model=UserRoleCountResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetching count of users per role",
    responses={
        **base_responses,
    },
)
async def role_count(
    org_id: int,
    per_page: int = 10,
    page: int = 1,
    sorted_by: str = None,
    role_name: str = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserRoleCountResponse:
    try:
        if db_user_base_token.type not in ('OrgAdmin', 'LNAdmin', 'BKLSuperAdmin'):
            raise user_exceptions.UserAccessException()
        
        results=[]
        db_org = await DBOrganisation.get_by(sql_driver, "id", org_id, exc=organisation_exceptions.OrganisationNotFoundException)
        db_role = await DBOrgUserRoles.get_all_by(sql_driver, "organisation_id",org_id, exc=org_user_role_exceptions.NotFoundException)
        for role in db_role:
            db_org_user = await DBOrgUser.get_all_by(sql_driver, "org_user_role_id", role.id, bypass_exc=True)
            db_org_supervisor = await DBOrgSupervisor.get_all_by(sql_driver, "org_user_role_id", role.id, bypass_exc=True)
            results.append({'role_id':role.id,'role_name':role.name,'users_count':len(db_org_user)+len(db_org_supervisor)})
        if sorted_by:
            if sorted_by=='role':
                results = sorted(results, key=lambda x: x["role_name"])
            elif sorted_by=='users':
                results = sorted(results, key=lambda x: x["users_count"])

        return UserRoleCountResponse(
                organisation_id=org_id,
                organisation_name=db_org.name,
                user_role_count = results
            )
    except Exception as e:
        logging.exception("error while getting user count for role")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    
@router.get(
    "/roles/modules",
    response_model=UserRoleModulesResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="listing the user role assigned sections count",
    responses={
        **base_responses,
    },
)
async def role_module_count(
    org_id: int,
    per_page: int = 10,
    page: int = 1,
    sorted_by: str = None,
    role_name: str = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserRoleModulesResponse:
    try:
        if db_user_base_token.type not in ('OrgAdmin', 'LNAdmin', 'BKLSuperAdmin'):
            raise user_exceptions.UserAccessException()
        
        db_org = await DBOrganisation.get_by(sql_driver, 'id', org_id, exc=organisation_exceptions.OrganisationNotFoundException)
        result=[]
        if role_name:
            db_role = await DBOrgUserRoles.get_by(sql_driver, "name", role_name, exc=org_user_role_exceptions.NotFoundException)
            db_modules = await DBUserModuleAssignment.get_all_by(sql_driver, 'org_user_role_id', db_role.id, bypass_exc=True)
            result.append({'role_id':db_role.id, 'role_name':db_role.name, 'modules_count':len(db_modules)})
            return UserRoleModulesResponse(
                organisation_id=org_id,
                organisation_name=db_org.name,
                modules_count=result
                )
        else:
            db_roles = await DBOrgUserRoles.get_all_by(sql_driver, 'organisation_id', org_id, exc=organisation_exceptions.OrganisationNotFoundException)
            for role in db_roles:
                db_modules = await DBUserModuleAssignment.get_all_by(sql_driver, 'org_user_role_id', role.id, bypass_exc=True)
                result.append({'role_id':role.id, 'role_name':role.name, 'modules_count':len(db_modules)})
            if sorted_by:
                if sorted_by=='role':
                    result = sorted(result, key=lambda x: x['role_name'])
                elif sorted_by=='modules':
                    result = sorted(result, key=lambda x: x['modules_count'])
        result = result
        return UserRoleModulesResponse(
            organisation_id=org_id,
            organisation_name=db_org.name,
            modules_count=result
        )
    except Exception as e:
        logging.info("error while getting module count")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    

@router.post(
    "/favorite",
    response_model=UserFavoriteResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="creating user favorite",
    responses={
        **base_responses,
    },
)
async def create_favorite(
    section_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserFavoriteResponse:
    try:
        db_section = await DBSection.get_by(sql_driver, "id", section_id, exc=section_exceptions.SectionNotFoundException)
        new_favorite = DBUserFavorites(
            user_id=db_user_base_token.id,
            section_id=section_id
        )
        await new_favorite.save(sql_driver)
        module = await DBModule.get_by(sql_driver, "id", db_section.module_id, exc=module_exceptions.ModuleNotFoundException)
        return UserFavoriteResponse(
            section_id=section_id,
            section_name=db_section.name,
            module_id=module.id,
            module_name=module.name
        )
    except Exception as e:
        logging.info("error while creating user favorite")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

    
@router.get(
    "/favorite",
    response_model=UserFavoritesResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetch user favorites by id",
    responses={
        **base_responses,
    },
)
async def fetch_favorites(
    section_name: str | None = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserFavoritesResponse:
    try:
        db_favorites = await DBUserFavorites.get_all_by(
            sql_driver,
            "user_id",
            db_user_base_token.id,
            bypass_exc=True
        )

        sections = []
        modules = []
        module_ids = []
        final_favorites = []

        for record in db_favorites:
            section = await DBSection.get_by(
                sql_driver, "id", record.section_id, bypass_exc=True
            )

            if section_name and section.name != section_name:
                continue

            if section:
                module = await DBModule.get_by(
                    sql_driver, "id", section.module_id, bypass_exc=True
                )

                sections.append({'section_name':section.name,'type':section.type})
                final_favorites.append(record.section_id)
                if module:
                    modules.append(module.name)
                    module_ids.append(module.id)

            

        return UserFavoritesResponse(
            favorites=[
                UserFavoriteResponse(
                    section_id=record,
                    section_name=section['section_name'],
                    type=section['type'],
                    module_id=module_id,
                    module_name=module,
                    is_favorite=True
                )
                for section, module, record, module_id in zip(sections, modules, final_favorites, module_ids)
            ]
        )

    except Exception as e:
        logging.info("error while fetching the user favorites")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.delete(
    "/favorite",
    response_model=UserFavoriteResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="delete the user favorite by section_id",
    responses={
        **base_responses,
    },
)
async def delete_favorite(
    section_id: int, 
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserFavoriteResponse:
    try:
        db_favorite = await DBUserFavorites.get_all_by(sql_driver, "section_id", section_id, exc=user_exceptions.UserFavoriteNotFoundException)
        for favorite in db_favorite:
            if favorite.user_id==db_user_base_token.id:
                record=favorite
                break
        else:
            raise user_exceptions.UserAccessException()
        await record.delete(sql_driver)
        db_section = await DBSection.get_by(sql_driver, "id", section_id, exc=section_exceptions.SectionNotFoundException)
        module = await DBModule.get_by(sql_driver, "id", db_section.module_id, exc=module_exceptions.ModuleNotFoundException)
        return UserFavoriteResponse(
            module_id=module.id,
            module_name=module.name,
            section_id=section_id,
            section_name=db_section.name
        )
    except Exception as e:
        logging.info("error while deleting favorite for user id")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    

@router.post(
    "/roles",
    response_model=UserRolesResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.CREATED,
    name="create_user_role",
    responses={
        **base_responses,
        403: {
            "description": org_user_role_exceptions.RoleAccessException.description,
            "model": CustomBaseException,
        },
    },
)
async def create_user_role(
    organisation_id: int,
    name: str,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> UserRolesResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', "OrgAdmin"):
            raise org_user_role_exceptions.RoleAccessException()
        
        role = DBOrgUserRoles(
            organisation_id=organisation_id,
            name=name
        )
        await role.save(sql_driver)

        org = await DBOrganisation.get_by(
            sql_driver,
            "id",
            organisation_id,
            exc=organisation_exceptions.OrganisationNotFoundException(),
        )
        
        return UserRolesResponse(
            roles=[{"id": role.id, "name": name, "organisation_id": organisation_id}],
            organisation_id=organisation_id,
            organisation_name=org.name,
        )
    except Exception as e:
        logging.exception(f"In /user/roles/: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.get(
    "/roles",
    response_model=UserRolesResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="get_user_roles_by_organisation",
    responses={
        **base_responses,
        404: {
            "description": org_user_role_exceptions.NotFoundException.description,
            "model": CustomBaseException,
        },
    },
)
async def get_user_roles_by_organisation(
    organisation_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> UserRolesResponse:
    try:
        db_roles = await DBOrgUserRoles.get_all_by(
            sql_driver,
            "organisation_id",
            organisation_id,
            bypass_exc=True
        )
        roles = [BaseRoleResponse(**role.dict()) for role in db_roles]

        org = await DBOrganisation.get_by(
            sql_driver,
            "id",
            organisation_id,
            exc=organisation_exceptions.OrganisationNotFoundException(),
        )
        return UserRolesResponse(roles=roles, organisation_id=organisation_id, organisation_name=org.name)
    except Exception as e:
        logging.exception(f"In /user/roles/{organisation_id}: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.delete(
    "/roles/{id}",
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="delete_user_role",
    responses={
        **base_responses,
        403: {
            "description": user_exceptions.UserAccessException.description,
            "model": CustomBaseException,
        },
    },
)
async def delete_user_role(
    id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
):
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', "OrgAdmin"):
            raise org_user_role_exceptions.RoleAccessException()
        deleted_role = await DBOrgUserRoles.get_by(
            sql_driver,
            "id",
            id,
            exc=org_user_role_exceptions.NotFoundException(),
        )
        await deleted_role.soft_delete(sql_driver)
        
        return "Role deleted successfully"
    except Exception as e:
        logging.exception(f"In /user/roles/{id}: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

@router.get(
    "/",
    response_model=OrgUsersResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="listing org users",
    responses={
        **base_responses,
    },
)
async def users_list(
    per_page: int = 10,
    page: int = 1,
    sorted_by: str = None,
    users_name: str = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> OrgUsersResponse:
    try:
        if db_user_base_token.type not in ('OrgAdmin', 'LNAdmin', 'BKLSuperAdmin', "OrgSupervisor"):
            raise user_exceptions.UserAccessException()
        
        query = """
        WITH combined_users AS (
            select u.id as id, u.first_name as first_name, u.last_name as last_name, ou.rank as rank, ou.flagged as is_flagged, ou.id_username as id_username, r.name as role_name,r.id as role_id, d.name as department_name, d.id as department_id,
            COALESCE((
                SELECT 
                    SUM(ual.progress)::integer / NULLIF((
                        SELECT COUNT(*)
                        FROM user_module_assignments uma
                        WHERE uma.org_user_role_id = ou.org_user_role_id
                    ), 0)
                FROM user_activity_logs ual
                WHERE ual.user_id = u.id
            ), 0) AS progress
            FROM users u
            JOIN org_users ou ON u.id = ou.user_id
            JOIN departments d ON ou.department_id = d.id
            JOIN org_user_roles r ON ou.org_user_role_id = r.id
        UNION ALL
           select u.id as id, u.first_name as first_name, u.last_name as last_name, os.rank as rank, os.flagged as is_flagged, os.id_username as id_username, r.name as role_name,r.id as role_id, d.name as department_name, d.id as department_id,
            COALESCE((
                SELECT 
                    SUM(ual.progress)::integer / NULLIF((
                        SELECT COUNT(*)
                        FROM user_module_assignments uma
                        WHERE uma.org_user_role_id = os.org_user_role_id
                    ), 0)
                FROM user_activity_logs ual
                WHERE ual.user_id = u.id
            ), 0) AS progress
            FROM users u
            JOIN org_supervisors os ON u.id = os.user_id
            JOIN departments d ON os.department_id = d.id
            JOIN org_user_roles r ON os.org_user_role_id = r.id 
        )
        SELECT *
        FROM combined_users
        """
        values = {}
        
        if sorted_by:
            if sorted_by=='last_name':
                query += " order by last_name ASC"
            elif sorted_by=='first_name':
                query += " order by first_name ASC"
            elif sorted_by=='rank':
                query += ' order by rank ASC'
            elif sorted_by=='id_username':
                query += ' order by id_username ASC'
            elif sorted_by=='role':
                query += ' order by role_name ASC'
            elif sorted_by == 'agency':
                query += ' order by department_name ASC'
            elif sorted_by == 'progress':
                query += ' order by progress DESC'
        else:
            query += " order by last_name ASC, first_name ASC"

        rows = await sql_driver.fetch_all(query, values)
        users = [
            {   
                "id": row.id,
                "first_name": row.first_name,
                "last_name": row.last_name,
                "rank": row.rank,
                "department_name": row.department_name,
                "id_username": row.id_username,
                "role": row.role_name,
                "progress": row.progress,
                "role_id": row.role_id,
                "department_id": row.department_id,
                "is_flagged": row.is_flagged,
            }
            for row in rows
        ]
        print(users)
        return OrgUsersResponse(users=users)

    except Exception as e:
        logging.exception("Error while fetching org users list")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

@router.get(
    "/users_role",
    response_model=UsersPerRoleResponse,
    response_model_exclude_unset=True,
    name="details of users for that role",
    status_code=HTTPStatus.OK,
    responses={
        **base_responses,
    },
)
async def user_details_per_role(
    role_id: int,
    per_page: int = 10,
    page: int = 1,
    sorted_by: str = None,
    department_id: int = None, 
    users_name: str = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UsersPerRoleResponse:
    try:
        if db_user_base_token.type not in ('OrgAdmin', 'LNAdmin', 'BKLSuperAdmin'):
            raise user_exceptions.UserAccessException()
        db_role= await DBOrgUserRoles.get_by(sql_driver, "id", role_id, exc=org_user_role_exceptions.NotFoundException)
        query = """
            SELECT u.first_name, u.last_name, d.name AS department, d.id as department_id
            FROM org_users ou
            JOIN users u ON ou.user_id = u.id
            JOIN departments d ON ou.department_id = d.id
            WHERE ou.org_user_role_id = :role_id
            """
        values={"role_id":role_id}
        if department_id:
            query += "and d.id = :department_id"
            values["department_id"]= department_id
        if users_name:
            name_parts = users_name.strip().split()
            if len(name_parts) == 1:
                query += " AND (u.first_name ILIKE :name OR u.last_name ILIKE :name)"
                values["name"] = f"%{name_parts[0]}%"
            elif len(name_parts) >= 2:
                query += " AND (u.first_name ILIKE :first_name AND u.last_name ILIKE :last_name)"
                values["first_name"] = f"%{name_parts[0]}%"
                values["last_name"] = f"%{name_parts[1]}%"

        results = await sql_driver.fetch_all(query, values)
        result = [{"last_name": row["last_name"],"first_name": row["first_name"],"department": row["department"], "department_id": row['department_id']} for row in results]
        print(result)
        if sorted_by:
            if sorted_by=='name':
                result = sorted(result, key=lambda x:x['last_name'])
            elif sorted_by=='department':
                result = sorted(result, key=lambda x:x['department'])
        return UsersPerRoleResponse(
            role_name=db_role.name,
            users_count=len(result),
            users=result
        )
    except Exception as e:
        logging.exception("Error while fetching org users per role")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

        

@router.get(
    "/{id}",
    response_model=OrgUserResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="get user details with progress",
    responses={
        **base_responses,
    },
)
async def get_user_details(
    id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> OrgUserResponse:
    try:
        if db_user_base_token.type not in ('OrgAdmin', 'LNAdmin', 'BKLSuperAdmin', 'OrgSupervisor'):
            raise user_exceptions.UserAccessException()
        db_user = await DBUser.get_by(sql_driver, "id", id, exc=user_exceptions.UserNotFoundException)
        if db_user.type == 'OrgUser':
            user = await DBOrgUser.get_by(sql_driver, "user_id", id, exc=user_exceptions.UserNotFoundException)
        elif db_user.type == 'OrgSupervisor':
            user = await DBOrgSupervisor.get_by(sql_driver, "user_id", id, exc=user_exceptions.UserNotFoundException)
        db_department = await DBDepartment.get_by(sql_driver, "id", user.department_id, exc=department_expections.DepartmentNotFoundException)
        db_role = await DBOrgUserRoles.get_by(sql_driver, "id", user.org_user_role_id, exc=org_user_role_exceptions.NotFoundException)
        db_sections = await DBUserModuleAssignment.get_all_by(sql_driver, "org_user_role_id", user.org_user_role_id, bypass_exc=True)
        query = """
            SELECT created_at, progress
            FROM user_activity_logs 
            WHERE user_id = :user_id and 
            deleted_at is null
            ORDER BY created_at ASC 
            """
        values = {"user_id": id}
        db_activity = await sql_driver.fetch_all(query,values)
        progress=0
        for record in db_activity:
            progress+=record['progress']
        if len(db_sections)>0:
            progress=progress//len(db_sections)
        if progress==100:
            latest_log_query = """
            SELECT GREATEST(MAX(created_at), MAX(updated_at)) AS completed_date
            FROM user_activity_logs 
            WHERE user_id = :user_id
            """
            record = await sql_driver.fetch_one(latest_log_query, {"user_id": id})
            completed_date = record["completed_date"] if record and record["completed_date"] else None
        else:
            completed_date=None
        if not db_activity:
            start_date = None
        else:
            start_date = db_activity[0]['created_at']
        return OrgUserResponse(
            first_name = db_user.first_name,
            last_name = db_user.last_name,
            role = db_role.name,
            department_name = db_department.name,
            start_date = start_date,
            completed_date= completed_date,
            progress= progress,
            is_flagged = user.flagged
        )
    except Exception as e:
        logging.exception("Error while fetching org user details")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))




@router.patch(
    "/roles/assignment",
    response_model=UserRoleAssignmentResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="assigning user role to the users",
    responses={
        **base_responses,
    },
)
async def user_role_assignment(
    request: UserRoleAssignmentRequest,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserRoleAssignmentResponse:
    try:
        if db_user_base_token.type not in ('OrgAdmin', 'LNAdmin', 'BKLSuperAdmin', 'OrgSupervisor'):
            raise user_exceptions.UserAccessException()
        
        for user_id in request.user_ids:
            user_role = await DBOrgUser.get_by(sql_driver, "user_id", user_id, bypass_exc=True)
            if not user_role:
                user_role = await DBOrgSupervisor.get_by(sql_driver, "user_id", user_id, bypass_exc=True)
            if user_role:
                await user_role.update(sql_driver, org_user_role_id=request.role_id)
            user_activity = await DBUserActivityLog.get_all_by(sql_driver,"user_id",user_id,bypass_exc=True)
            for activity in user_activity:
                await activity.delete(sql_driver)
        users = []
        for user_id in request.user_ids:
            db_user = await DBOrgUser.get_by(sql_driver, 'user_id', user_id, bypass_exc=True)
            if not db_user:
                db_user = await DBOrgSupervisor.get_by(sql_driver, 'user_id', user_id, bypass_exc=True)
            user = await DBUser.get_by(sql_driver, 'id', user_id, exc=user_exceptions.UserNotFoundException)
            users.append({"first_name":user.first_name,"last_name":user.last_name,"org_user_role_id":db_user.org_user_role_id,"rank":db_user.rank,"id_username":db_user.id_username})
        return UserRoleAssignmentResponse(
            users = users
        )
    except Exception as e:
        logging.exception("error while assigning user role")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    
## EXTRA ENDPOINTS

@router.get(
    "/roles/{id}",
    response_model=UserRolesResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="get_user_role_by_id",
    responses={
        **base_responses,
        404: {
            "description": org_user_role_exceptions.NotFoundException.description,
            "model": CustomBaseException,
        },
    },
)
async def get_user_role_by_id(
    id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> UserRolesResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise org_user_role_exceptions.RoleAccessException()
        
        role = await DBOrgUserRoles.get_by(
            sql_driver,
            "id",
            id,
            exc=org_user_role_exceptions.NotFoundException(),
        )
        org = await DBOrganisation.get_by(
            sql_driver,
            "id",
            role.organisation_id,
            exc=organisation_exceptions.OrganisationNotFoundException(),
        )
        return UserRolesResponse(
            roles=[{"id": role.id, "name": role.name, "organisation_id": role.organisation_id}],
            organisation_id=role.organisation_id,
            organisation_name=org.name,
        )
    except Exception as e:
        logging.exception(f"In /user/roles/{id}: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.patch(
    "/roles/{id}",
    response_model=UserRolesResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="update_user_role",
    responses={
        **base_responses,
        403: {
            "description": org_user_role_exceptions.RoleAccessException.description,
            "model": CustomBaseException,
        },
    },
)
async def update_user_role(
    id: int,
    newName: str | None = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> UserRolesResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin'):
            raise org_user_role_exceptions.RoleAccessException()
        
        if not newName:
            raise user_exceptions.InvalidInputException("new name must be provided.")
        role = await DBOrgUserRoles.get_by(
            sql_driver,
            "id",
            id,
            exc=org_user_role_exceptions.NotFoundException(),
        )
        await role.update(
            sql_driver,
            name=newName if newName else role.name
        )
        org = await DBOrganisation.get_by(
            sql_driver,
            "id",
            role.organisation_id,
            exc=organisation_exceptions.OrganisationNotFoundException(),
        )
        return UserRolesResponse(
            roles=[{"id": role.id, "name": role.name, "organisation_id": role.organisation_id}],
            organisation_id=role.organisation_id,
            organisation_name=org.name,
        )
    except Exception as e:
        logging.exception(f"In /user/roles/{id}: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
