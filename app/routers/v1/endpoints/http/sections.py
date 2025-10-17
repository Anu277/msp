import logging
from fastapi import APIRouter, Depends
from typing import Literal
from databases import Database
from http import HTTPStatus
from datetime import datetime
from app.exceptions import (
    base as base_exceptions,
    section as section_exceptions,
    user as user_exceptions,
    org_user_role as org_user_role_exceptions,
    module as module_exceptions,
    organisation as organisation_exceptions
)
from app.models.exception import CustomBaseException
from app.core.database.sql_driver import get_sql_driver
from app.services.dependencies import fetch_db_user_from_access_token
from app.models.user import DBUserBaseToken
from app.models.org_user import DBOrgUser
from app.models.user import DBUser
from app.models.org_supervisor import DBOrgSupervisor
from app.models.section import DBSection
from app.models.learning import DBlearning
from app.models.scenario import DBScenario
from app.models.scenario_step import DBScenarioStep
from app.models.video import DBVideo
from app.models.learning_video import DBlearningVideo
from app.models.view_log import DBViewLog
from app.models.key_takeaway import DBKeyTakeaway
from app.models.user_favorite import DBUserFavorites
from app.models.user_module_assignment import DBUserModuleAssignment
from app.models.org_user_role import DBOrgUserRoles
from app.models.module import DBModule
from app.models.user_activity_log import DBUserActivityLog
from app.schemas.v1.response import SectionResponse, VideoResponse, StepResponse, SectionAnalyticResponse, SectionSearchResponse, SectionUpdateResponse, NextSectionResponse
from app.schemas.v1.request import SectionRequest, SectionUpdateRequest
from app.schemas.v1.response import UserAssignmentResponse, UserAssignmentsResponse, UserSectionAssignmentResponse
from app.core.s3client import get_s3_client, get_bucket_name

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
    "/assignment",
    response_model=UserAssignmentResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="assigning user to a section",
    responses={
        **base_responses
    },
)
async def assign_module(
    org_user_role_id: int,
    section_id: int,
    module_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserAssignmentResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise user_exceptions.UserAccessException()
        
        db_org_user_role = await DBOrgUserRoles.get_by(sql_driver, "id", org_user_role_id, exc=org_user_role_exceptions.NotFoundException)
        db_module = await DBModule.get_by(sql_driver, "id", module_id, exc=module_exceptions.ModuleNotFoundException)
        
        if db_org_user_role.organisation_id!=db_module.organisation_id:
            raise organisation_exceptions.OrganisationAccessException()
        
        db_section = await DBSection.get_by(sql_driver, "id", section_id, exc=section_exceptions.SectionNotFoundException)
        if db_module.id!=db_section.module_id:
            raise module_exceptions.ModuleAccessException()
        
        db_module_assignment = await DBUserModuleAssignment.get_all_by(sql_driver, "org_user_role_id", org_user_role_id, bypass_exc=True)
        if db_module_assignment:
            for record in db_module_assignment:
                if record.module_id==module_id and record.section_id==section_id:
                    record.org_user_role_id = org_user_role_id
                    record.module_id = module_id
                    record.section_id = section_id
                    await record.update(sql_driver)
                    break
            else:
                new_user_section = DBUserModuleAssignment(
                    org_user_role_id=org_user_role_id,
                    module_id=module_id,
                    section_id=section_id
                )
                await new_user_section.save(sql_driver)
        else:
            new_user_section = DBUserModuleAssignment(
                org_user_role_id=org_user_role_id,
                module_id=module_id,
                section_id=section_id
            )
            await new_user_section.save(sql_driver)

        return UserAssignmentResponse(
            message="assigned section to user",
            org_user_role_id=org_user_role_id,
            org_user_role=db_org_user_role.name,
            module_id=module_id,
            module_name=db_module.name,
            section_id=section_id,
            section_name=db_section.name
        )
    except Exception as e:
        logging.info("error while assigning the section module to user")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    

@router.get(
    "/assignment/{org_user_role_id}",
    response_model=UserSectionAssignmentResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetching sections assigned to user role",
    responses={**base_responses},
)
async def sections_assigned(
    org_user_role_id: int,
    per_page: int = 10,
    page: int = 1,
    sorted_by: str = None,
    module_id: int = None,
    section_name: str = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserSectionAssignmentResponse:
    try:
        if db_user_base_token.type not in ('OrgAdmin', 'LNAdmin', 'BKLSuperAdmin'):
            raise user_exceptions.UserAccessException()
        values={"org_user_role_id":org_user_role_id}
        query = f"""
            SELECT
                m.id AS module_id,
                m.name AS module_name,
                s.id AS section_id,
                s.name AS section_name,
                CASE
                    WHEN sa.id IS NOT NULL THEN TRUE
                    ELSE FALSE
                END AS is_assigned
            FROM modules m
            JOIN sections s ON s.module_id = m.id and s.deleted_at IS NULL and m.deleted_at IS NULL
            LEFT JOIN user_module_assignments sa 
                ON sa.section_id = s.id
                AND sa.org_user_role_id = :org_user_role_id
                AND sa.deleted_at IS NULL
        """

        if module_id:
            query+= " and m.id = :module_id"
            values['module_id'] = module_id

        if section_name:
            query+=" and s.name ILIKE :section_name"
            values['section_name'] = f"%{section_name}%"
        if sorted_by:
            if sorted_by=='module':
                query+= " order by m.name"
            elif sorted_by=='section':
                query+= " order by s.name"
            elif sorted_by=='isAssigned':
                query+= " order by is_assigned asc"
        else:
            query+=" ORDER BY m.name, s.name"
        
        rows = await sql_driver.fetch_all(query, values)

        response_data = []
        for row in rows:
            response_data.append({
                'module_id': row['module_id'],
                'module_name': row['module_name'],
                'section_id': row['section_id'],
                'section_name': row['section_name'],
                'is_assigned': row['is_assigned'],
            })

        return UserSectionAssignmentResponse(modules=response_data)

    except Exception as e:
        logging.info("error while fetching the module section by role")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

@router.delete(
    "/assignment",
    response_model=UserAssignmentResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="delete the assigned section",
    responses={
        **base_responses,
    },
)
async def delete_assigned_section(
    section_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> UserAssignmentResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise user_exceptions.UserAccessException()
        
        query = """
        UPDATE user_module_assignments
        SET deleted_at = :deleted_at
        WHERE section_id = :section_id
          AND deleted_at IS NULL
        """
        values = {
            "section_id": section_id,
            "deleted_at": datetime.utcnow(),
        }
        await sql_driver.execute(query, values)

        # Fetch for response
        db_section = await DBSection.get_by(sql_driver, "id", section_id, exc=section_exceptions.SectionNotFoundException)
        
        return UserAssignmentResponse(
            section_id=section_id,
            section_name=db_section.name
        )
    except Exception as e:
        logging.info("Error while deleting specific section assignment")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    
@router.post(
    "/",
    response_model=SectionResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="creating section",
    responses={
        **base_responses,
        409: {
            "description": section_exceptions.DuplicateSectionNameException.description,
            "model": CustomBaseException,
        },
    },
)
async def create_section(
    request: SectionRequest,
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
    sql_driver: Database = Depends(get_sql_driver),
) -> SectionResponse:
    try:
        if db_user_base_token.type not in ('BKLSuperAdmin'):
            raise module_exceptions.ModuleAccessException()
        
        if request.type not in ('learning', 'scenario'):
            raise section_exceptions.InvalidSectionTypeException()
        
        if request.type == "scenario" and not request.scenario_steps:
            raise section_exceptions.ScenarioStepsNotProvidedException()
        
        order = 1
        q = """
            select "order" from sections 
            order by created_at desc
            limit 1
        """
        result = await sql_driver.execute(q)
        if result:
            order = result+1
        
        new_section_id = await DBSection.insert_section(
            section=request,
            order=order,
            sql_driver=sql_driver,
        )


        for takeaway in request.key_takeaways:
            new_key_takeaway = DBKeyTakeaway(
                section_id=new_section_id,
                takeaway=takeaway
            )
            await new_key_takeaway.save(sql_driver)

        if request.type == "learning":

            new_learning = DBlearning(
                section_id=new_section_id,
            )
            await new_learning.save(sql_driver)

            learning = await DBlearning.get_by(sql_driver, 'section_id', new_section_id, exc=section_exceptions.learningNotFoundException)
            learning_id = learning.id
            learning_video = await DBlearningVideo.get_by(
                sql_driver, 'learning_id', learning_id, bypass_exc=True
            )
            if learning_video:
                # If the learning already has a video, we can update it
                learning_video.video_id = request.video_id

                learning = await DBlearning.get_by(
                sql_driver, 'id', learning_id, exc=section_exceptions.learningNotFoundException
                )

                user_activity_logs = await DBUserActivityLog.get_all_by(
                    sql_driver, 'section_id', learning.section_id
                )
                for log in user_activity_logs:
                    await log.delete(sql_driver)
                await learning_video.update(sql_driver)
            else:
                learning_video = DBlearningVideo(
                    learning_id=learning_id,
                    video_id=request.video_id
                )
                await learning_video.save(sql_driver)
            
        elif request.type == "scenario":
            new_scenario = DBScenario(
                section_id=new_section_id,
                introduction=request.scenario_introduction,
            )
            await new_scenario.save(sql_driver)

            for step in request.scenario_steps:
                learning_scenario_id = await DBlearning.get_by(sql_driver, "section_id", step.learning_id, exc=section_exceptions.learningNotFoundException)
                new_step = DBScenarioStep(
                    scenario_id=new_scenario.id,
                    name=step.name,
                    description=step.description,
                    step_number=step.step_number,
                    learning_id=learning_scenario_id.id,
                )
                await new_step.save(sql_driver)

        return SectionResponse(
            section_id=new_section_id,
            name=request.name,
            description=request.description,
            tags=request.tags,
            module_id=request.module_id,
            type=request.type
        )
    
    except Exception as e:
        logging.exception(f"create section error: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.get(
    "/videos",
    response_model=list[SectionResponse],
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="sections with videos",
    responses={
        **base_responses,
        404: {
            "description": section_exceptions.NoResultsFoundException.description,
            "model": CustomBaseException,
        },
    },
)
async def sections_video(
    per_page: int | None = None,
    page: int | None = None,
    sort_by: Literal['module_name', 'section_name'] | None = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> list[SectionResponse]:
    try:
        q = """
            SELECT 
            s.id AS id, 
            s.name AS name, 
            s.description AS description, 
            s.tags AS tags, 
            s.module_id AS module_id, 
            s.type AS type,
            m.name AS module_name
        FROM sections s
        JOIN modules m
            ON s.module_id = m.id and s.deleted_at IS NULL and m.deleted_at IS NULL
        WHERE s.type= :type
        """

        if sort_by:
            if sort_by == "module_name":
                q += " ORDER BY m.name ASC"
            elif sort_by == "section_name":
                q += " ORDER BY s.name ASC"

        values = {
            "type": "learning"
        }

        results = await sql_driver.fetch_all(q, values)

        return [
            SectionResponse(
                section_id=section.id,
                name=section.name,
                description=section.description,
                tags=section.tags,
                module_id=section.module_id,
                module_name=section.module_name,
                type=section.type
            )
            for section in results
        ]

    except Exception as e:
        logging.exception(f"error in fetching sections for videos {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    

@router.get(
    "/",
    response_model=list[SectionSearchResponse],
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetch all sections",
    responses={
        **base_responses,
        404: {
            "description": section_exceptions.NoResultsFoundException.description,
            "model": CustomBaseException,
        },
    },
)
async def fetch_sections(
    user_id: int | None = None,
    is_complete: bool | None = None,
    module_id: int | None = None,
    section_name: str | None = None,
    type: str | None = None,
    per_page: int | None = None,
    page: int | None = None,
    sort_by: Literal['name', 'module_id', 'section_name', 'type'] | None = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> list[SectionSearchResponse]:
    try:
        if not user_id:
            user_id = db_user_base_token.id

        db_sections = await DBSection.filter_by(
            sql_driver,
            is_complete=is_complete,
            module_id=module_id,
            section_name=section_name,
            type=type,
            user_id=user_id,
            sort_by=sort_by,
            per_page=per_page,
            page=page,
            exc=section_exceptions.NoResultsFoundException,
        )
        return [
            SectionSearchResponse(
                section_id=section.id,
                name=section.name,
                progress=section.progress,
                description=section.description,
                tags=section.tags,
                module_id=section.module_id,
                module_name=section.module_name,
                type=section.type,
                is_complete=section.is_complete,
                completed_on= section.completed_on,
                is_favorite=section.is_favorite,
                views=section.views,
                transcript=section.transcript,
            )
            for section in db_sections
        ]

    
    except Exception as e:
        logging.exception(f"error in searching sections {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))



@router.get(
    "/all",
    response_model=list[SectionSearchResponse] | None,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="search sections",
    responses={
        **base_responses,
        404: {
            "description": section_exceptions.NoResultsFoundException.description,
            "model": CustomBaseException,
        },
    },
)
async def search_sections(
    user_id: int | None = None,
    is_complete: bool | None = None,
    module_id: int | None = None,
    section_name: str | None = None,
    type: str | None = None,
    per_page: int | None = None,
    page: int | None = None,
    sort_by: Literal['module_name', 'section_name', 'type', 'progress', 'views', 'order'] | None = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> list[SectionSearchResponse] | None:
    try:
        if not user_id:
            user_id = db_user_base_token.id 
        user = await DBUser.get_by(sql_driver, 'id', user_id, exc=user_exceptions.UserNotFoundException)

        if user.type not in ('OrgUser', 'OrgSupervisor'):
            return None
        if user.type=='OrgUser':
            db_user = await DBOrgUser.get_by(sql_driver, "user_id", user_id, exc=user_exceptions.UserNotFoundException)
        elif user.type=='OrgSupervisor':
            db_user = await DBOrgSupervisor.get_by(sql_driver, "user_id", user_id, exc=user_exceptions.UserNotFoundException)

        db_sections = await DBSection.filter_all_by(
            sql_driver,
            is_complete=is_complete,
            module_id=module_id,
            section_name=section_name,
            type=type,
            user_id=user_id,
            role_id=db_user.org_user_role_id,
            sort_by=sort_by,
            per_page=per_page,
            page=page,
            exc=section_exceptions.NoResultsFoundException,
        )
        return [
            SectionSearchResponse(
                section_id=section.id,
                name=section.name,
                progress=section.progress,
                description=section.description,
                tags=section.tags,
                module_id=section.module_id,
                module_name=section.module_name,
                type=section.type,
                is_complete=section.is_complete,
                completed_on= section.completed_on,
                is_favorite=section.is_favorite,
                views=section.views,
                button_label=section.button_label
            )
            for section in db_sections
        ]

    
    except Exception as e:
        logging.exception(f"error in searching sections {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    

@router.get(
    "/next",
    response_model=NextSectionResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetch next section title",
    responses={
        **base_responses,
        404: {
            "description": section_exceptions.NoResultsFoundException.description,
            "model": CustomBaseException,
        },
    },
)
async def next_section(
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> NextSectionResponse:
    try:
        print(db_user_base_token.id,"id")
        if db_user_base_token.type in ("OrgUser"):
            db_user =  await DBOrgUser.get_by(sql_driver, "user_id", db_user_base_token.id, exc=user_exceptions.UserNotFoundException)
            role_id = db_user.org_user_role_id
        elif db_user_base_token.type in ('OrgSupervisor'):
            db_supervisor = await DBOrgSupervisor.get_by(sql_driver, "user_id", db_user_base_token.id, exc=user_exceptions.UserNotFoundException)
            role_id = db_supervisor.org_user_role_id
        else:
            return None
        q = """ 
            SELECT 
            s.id AS section_id,
            s.name AS section_name,
            s.type AS section_type,
            s."order" AS section_order,
            m.name AS module_name,
            CASE 
                WHEN uf.section_id IS NOT NULL THEN TRUE
                ELSE FALSE
            END AS is_favorite
            FROM sections s
            JOIN user_module_assignments uma 
                ON uma.section_id = s.id
            LEFT JOIN modules m 
                ON m.id = s.module_id
            LEFT JOIN user_favorites uf 
                ON uf.section_id = s.id AND uf.user_id = :user_id
            WHERE uma.org_user_role_id = :role_id and s.deleted_at IS NULL and m.deleted_at IS NULL
            AND s.id NOT IN (
                SELECT section_id
                FROM user_activity_logs
                WHERE user_id = :user_id AND progress = 100
            )
            ORDER BY s."order"
            LIMIT 1
        """

        params = ({"role_id": role_id, "user_id": db_user_base_token.id})
        result = await sql_driver.fetch_one(q, params)
        print(result)

        if result and len(result) > 0:
            return NextSectionResponse(
                section_id=result["section_id"],
                section_name=result["section_name"],
                module_name=result["module_name"],
                section_type=result["section_type"],
                is_favorite=result["is_favorite"],
                order=result["section_order"]
            )

        return NextSectionResponse(
            completed=True
        )

    except Exception as e:
        logging.info("error while getting next section of training")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    


@router.get(
    "/count",
    status_code=HTTPStatus.OK,
    name="count of incomplete sections",
    responses={
        **base_responses,
        404: {
            "description": section_exceptions.NoResultsFoundException.description,
            "model": CustomBaseException,
        },
    },
)
async def count_incomplete_sections(
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
):
    try:
        if db_user_base_token.type not in ('OrgUser', 'OrgSupervisor'):
            return {"count": None}
        elif db_user_base_token.type == 'OrgUser':
            db_user = await DBOrgUser.get_by(sql_driver, "user_id", db_user_base_token.id, exc=user_exceptions.UserNotFoundException)
        elif db_user_base_token.type == 'OrgSupervisor':
            db_user= await DBOrgSupervisor.get_by(sql_driver, "user_id", db_user_base_token.id, exc=user_exceptions.UserNotFoundException)
        
        db_section = await DBSection.filter_all_by(
            sql_driver,
            is_complete=False,
            user_id=db_user_base_token.id,
            role_id=db_user.org_user_role_id,
            exc=section_exceptions.NoResultsFoundException,
        )

        return {"count":len(db_section)}
    
    except Exception as e:
        logging.exception(f"error in counting incomplete sections {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    
@router.get(
    "/analytics",
    response_model=list[SectionAnalyticResponse],
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetch section analytics",
    responses={
        **base_responses,
        404: {
            "description": section_exceptions.NoResultsFoundException.description,
            "model": CustomBaseException,
        },
    },
)
async def fetch_section_analytics(
    module_id: int | None = None,
    timeframe: str | None = None,
    section_name: str | None = None,
    per_page: int = 10,
    page: int = 1,
    sort_by: Literal['module_name', 'section_name', 'type', 'last_updated', 'views'] | None = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> list[SectionAnalyticResponse]:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise user_exceptions.UserAccessException()
        
        results = await DBViewLog.get_analytics(
            sql_driver,
            module_id=module_id,
            section_name=section_name,
            timeframe=timeframe,
            per_page=per_page,
            page=page,
            sort_by=sort_by,
            bypass_exc=True,
            exc=section_exceptions.NoResultsFoundException
        )

        return [
            SectionAnalyticResponse(
                section_id=result['section_id'],
                section_name=result['section_name'],
                module_name=result['module_name'],
                module_id=result['module_id'],
                views= result['views'],
                updated_at= result['updated_at'],
                type=result['type']
            ) for result in results
        ]
    
    except Exception as e:
        logging.exception(f"error in fetching section analytics {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    
@router.get(
    "/{id}",
    response_model=SectionResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetch section by id",
    responses={
        **base_responses,
    },
)
async def fetch_sections(
    id: int,
    is_searched: bool = False,
    is_edit_mode: bool = False,
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
    sql_driver: Database = Depends(get_sql_driver),
    s3_client=Depends(get_s3_client)
) -> SectionResponse:
    try:
        section = await DBSection.get_by(sql_driver, 'id', id, exc=section_exceptions.SectionNotFoundException)
        module = await DBModule.get_by(sql_driver, "id", section.module_id, exc=module_exceptions.ModuleNotFoundException)

        if not is_edit_mode:
            db_view_log = DBViewLog(
                user_id=db_user_base_token.id,
                section_id=section.id,
                is_searched=is_searched,
            )
            await db_view_log.save(sql_driver)


        if section.type == 'learning':
            learning =  await DBlearning.get_by(sql_driver, "section_id", id, bypass_exc=True)
            learning_video = await DBlearningVideo.get_by(sql_driver, "learning_id", learning.id, bypass_exc=True)

            video = await DBVideo.get_by(sql_driver, "id", learning_video.video_id, bypass_exc=True)
            if video:
                video_link = None
                if video.link:
                    video_link = s3_client.generate_presigned_url(
                        'get_object',
                        Params={'Bucket': get_bucket_name(), 'Key': video.link},
                        ExpiresIn=3600
                    )

                thumbnail_link = None
                if video.thumbnail_link:
                    thumbnail_link = s3_client.generate_presigned_url(
                        'get_object',
                        Params={'Bucket': get_bucket_name(), 'Key': video.thumbnail_link},
                        ExpiresIn=3600
                    )
                captions_link = None
                if video.captions_link:
                    captions_link = s3_client.generate_presigned_url(
                        'get_object',
                        Params={'Bucket': get_bucket_name(), 'Key': video.captions_link},
                        ExpiresIn=3600
                    )
            user_activities = await DBUserActivityLog.get_all_by(
                sql_driver, "user_id", db_user_base_token.id, bypass_exc=True, exc=base_exceptions.NotFoundException
            )
            start_at = None
            if user_activities:
                for activity in user_activities:
                    if activity.section_id == section.id and activity.progress < 100:
                        start_at = video.duration * (activity.progress / 100)
                        break
            progress=0
            if user_activities:
                db_user_activity_log = await DBUserActivityLog.get_by_filter(sql_driver, "user_id", db_user_base_token.id, "section_id", id, bypass_exc=True)
                progress = db_user_activity_log.progress if db_user_activity_log else 0


            favorite = None
            db_favorites = await DBUserFavorites.get_all_by(sql_driver, "section_id", id, bypass_exc=True)
            if db_favorites:
                for record in db_favorites:
                    if record.user_id==db_user_base_token.id:
                        favorite=True
                        break
            keytakeaways=[]
            db_keytakeaways = await DBKeyTakeaway.get_all_by(sql_driver, "section_id", id, bypass_exc=True)
            for record in db_keytakeaways:
                keytakeaways.append(record.takeaway)

            return SectionResponse(
                section_id=section.id,
                name=section.name,
                description=section.description,
                tags=section.tags,
                module_id=section.module_id,
                module_name=module.name,
                type=section.type,
                keytakeaways=keytakeaways,
                progress=progress,
                order=section.order,
                is_favorite=favorite, 
                video=VideoResponse(
                    id=video.id,
                    link=video_link,
                    thumbnail_link=thumbnail_link,    
                    duration=video.duration,
                    transcript=video.transcript,
                    start_at=start_at,
                    captions_link=captions_link,
                )
            )

        else:
            scenario = await DBScenario.get_by(sql_driver, "section_id", id, bypass_exc=True)
            steps = await DBScenarioStep.get_all_by(sql_driver, "scenario_id", scenario.id)
            transcripts = []
            learning_sections = []
            learning_modules = []
            learning_video_links = []
            learning_sections_id = []
            captions=[]
            for step in steps:
                db_learning_video = await DBlearningVideo.get_by(sql_driver, "learning_id", step.learning_id, bypass_exc=True)
                db_video = await DBVideo.get_by(sql_driver, "id", db_learning_video.video_id, bypass_exc=True)
                if db_video:
                    video_link = None
                    if db_video.link:
                        video_link = s3_client.generate_presigned_url(
                            'get_object',
                            Params={'Bucket': get_bucket_name(), 'Key': db_video.link},
                            ExpiresIn=3600
                        )
                    captions_link = None
                    if db_video.captions_link:
                        captions_link = s3_client.generate_presigned_url(
                            'get_object',
                            Params={'Bucket': get_bucket_name(), 'Key': db_video.captions_link},
                            ExpiresIn=3600
                        )
                db_learning = await DBlearning.get_by(sql_driver, "id", step.learning_id, bypass_exc=True)
                db_section = await DBSection.get_by(sql_driver, "id", db_learning.section_id, bypass_exc=True)
                db_module = await DBModule.get_by(sql_driver, "id", db_section.module_id, bypass_exc=True)
                learning_video_links.append({"video_link":video_link})
                learning_sections.append({"section": db_section.name})
                learning_sections_id.append({"section_id": db_section.id})
                learning_modules.append({"module": db_module.name})
                transcripts.append({"transcript":db_video.transcript})
                captions.append({"captions":captions_link})

            user_activities = await DBUserActivityLog.get_all_by(
                sql_driver, "user_id", db_user_base_token.id, bypass_exc=True, exc=base_exceptions.NotFoundException
            )
            scenario_introduction = scenario.introduction
            progress=0
            if user_activities:
                db_user_activity_log = await DBUserActivityLog.get_by_filter(sql_driver, "user_id", db_user_base_token.id, "section_id", id, bypass_exc=True)
                if db_user_activity_log:
                    progress=db_user_activity_log.progress

            favorite = None
            db_favorites = await DBUserFavorites.get_all_by(sql_driver, "section_id", id, bypass_exc=True)
            if db_favorites:
                for record in db_favorites:
                    if record.user_id==db_user_base_token.id:
                        favorite=True
                        break
            keytakeaways=[]
            db_keytakeaways = await DBKeyTakeaway.get_all_by(sql_driver, "section_id", id, bypass_exc=True)
            for record in db_keytakeaways:
                keytakeaways.append(record.takeaway)

            return SectionResponse(
                section_id=section.id,
                scenario_introduction=scenario_introduction,
                name=section.name,
                description=section.description,
                tags=section.tags,
                module_id=section.module_id,
                module_name=module.name,
                type=section.type,
                order=section.order,
                keytakeaways=keytakeaways,
                progress=progress,
                is_favorite=favorite,
                steps=[StepResponse(
                    id=step.id,
                    name=step.name,
                    description=step.description,
                    step_number=step.step_number,
                    learning_id=step.learning_id,
                    transcript=t['transcript'],
                    learning_module=m['module'],
                    learning_section=s['section'],
                    learning_section_id=s_id['section_id'],
                    learning_video_link=l['video_link']
                ) for step,t,m,s,l,s_id in zip(steps, transcripts, learning_modules, learning_sections, learning_video_links, learning_sections_id)]
            )

    except Exception as e:
        logging.exception(f"fetching section by id: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    

@router.patch(
    "/{id}",
    response_model=SectionUpdateResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="update the section by id",
    responses={**base_responses},
)
async def update_section(
    id: int,
    request: SectionUpdateRequest,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> SectionUpdateResponse:
    try:
        if db_user_base_token.type not in ('BKLSuperAdmin',):
            raise user_exceptions.UserAccessException()

        db_section = await DBSection.get_by(
            sql_driver, "id", id, exc=section_exceptions.SectionNotFoundException
        )

        update_fields = {
            field: value
            for field, value in request.dict().items()
            if field in ["name", "description", "tags", "module_id"] and value is not None
        }
        if update_fields:
            await db_section.update(sql_driver, **update_fields)

        key_takeaways = []
        if request.key_takeaways is not None:
            keytakeaways = await DBKeyTakeaway.get_all_by(sql_driver, "section_id", db_section.id, bypass_exc=True)
            if keytakeaways:
                for kt in keytakeaways:
                    await kt.delete(sql_driver)
            for takeaway in request.key_takeaways:
                new_kt = DBKeyTakeaway(section_id=db_section.id, takeaway=takeaway)
                await new_kt.save(sql_driver)
            key_takeaways = request.key_takeaways
        else:
            kts = await DBKeyTakeaway.get_all_by(sql_driver, "section_id", db_section.id, bypass_exc=True)
            key_takeaways = [kt.takeaway for kt in kts]

        video_id = None
        scenario_intro = None
        scenario_steps = []

        if db_section.type == "learning":
            learning = await DBlearning.get_by(sql_driver, 'section_id', db_section.id, exc=section_exceptions.learningNotFoundException)

            if request.video_id:
                learning_video = await DBlearningVideo.get_by(sql_driver, 'learning_id', learning.id, bypass_exc=True)
                if learning_video:
                    learning_video.video_id = request.video_id

                    user_logs = await DBUserActivityLog.get_all_by(sql_driver, 'section_id', db_section.id, bypass_exc=True)
                    for log in user_logs:
                        await log.delete(sql_driver)

                    await learning_video.update(sql_driver)
                else:
                    new_video = DBlearningVideo(learning_id=learning.id, video_id=request.video_id)
                    await new_video.save(sql_driver)

            latest_video = await DBlearningVideo.get_by(sql_driver, 'learning_id', learning.id, bypass_exc=True)
            video_id = latest_video.video_id if latest_video else None

        elif db_section.type == "scenario":
            scenario = await DBScenario.get_by(sql_driver, 'section_id', db_section.id, exc=section_exceptions.ScenarioNotFoundException)

            if request.scenario_introduction:
                scenario.introduction = request.scenario_introduction
                await scenario.update(sql_driver)

            scenario_intro = scenario.introduction

            if request.scenario_steps is not None:
                steps = await DBScenarioStep.get_all_by(sql_driver, "scenario_id", scenario.id, bypass_exc=True)
                for step in steps:
                    await step.delete(sql_driver)
                for step in request.scenario_steps:
                    learning = await DBlearning.get_by(sql_driver, "section_id", step.learning_id, exc=section_exceptions.learningNotFoundException)
                    new_step = DBScenarioStep(
                        scenario_id=scenario.id,
                        name=step.name,
                        description=step.description,
                        step_number=step.step_number,
                        learning_id=learning.id,
                    )
                    await new_step.save(sql_driver)

            steps = await DBScenarioStep.get_all_by(sql_driver, "scenario_id", scenario.id, bypass_exc=True)
            scenario_steps = [
                StepResponse(
                    id=s.id,
                    name=s.name,
                    description=s.description,
                    step_number=s.step_number,
                    learning_id=s.learning_id
                ) for s in steps
            ]

        return SectionUpdateResponse(
            section_id=db_section.id,
            name=db_section.name,
            description=db_section.description,
            tags=db_section.tags,
            module_id=db_section.module_id,
            type=db_section.type,
            key_takeaways=key_takeaways,
            video_id=video_id,
            scenario_introduction=scenario_intro,
            scenario_steps=scenario_steps or None,
        )

    except Exception as e:
        logging.exception(f"error in updating section: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.delete(
    "/{id}",
    response_model=SectionResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="delete the section by id",
    responses={
        **base_responses,
    },
)
async def delete_module(
    id:int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> SectionResponse:
    try:
        if db_user_base_token.type not in ('BKLSuperAdmin'):
            raise user_exceptions.UserAccessException()
        
        db_section = await DBSection.get_by(sql_driver, "id", id, exc=section_exceptions.SectionNotFoundException)
        await db_section.soft_delete(sql_driver)

        if db_section.type == "learning":
            db_learning = await DBlearning.get_by(sql_driver, "section_id", id, bypass_exc=True)
            await db_learning.soft_delete(sql_driver)
            db_videos = await DBlearningVideo.get_all_by(sql_driver, "learning_id", db_learning.id)
            for video in db_videos:
                await video.soft_delete(sql_driver)
            db_steps = await DBScenarioStep.get_all_by(sql_driver, "learning_id", db_learning.id, bypass_exc=True)
            for step in db_steps:
                await step.soft_delete(sql_driver)
        elif db_section.type == "scenario":
            db_scenario = await DBScenario.get_by(sql_driver, "section_id", id, bypass_exc=True)
            await db_scenario.soft_delete(sql_driver)
            db_steps = await DBScenarioStep.get_all_by(sql_driver, "scenario_id", db_scenario.id)
            for step in db_steps:
                await step.soft_delete(sql_driver)
            

        return SectionResponse(
            section_id=db_section.id,
            name = db_section.name,
            description = db_section.description,
            tags = db_section.tags,
            module_id = db_section.module_id,
            type = db_section.type
        )
    
    except Exception as e:
        logging.exception(f"error in deleting section {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
  

## EXTRA ENDPOINTS
    
@router.get(
    "/assignment",
    response_model=UserAssignmentsResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetching module sections by user role",
    responses={
        **base_responses,
    },
)
async def fetching_sections_by_role(
    org_user_role_id:int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> UserAssignmentsResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise user_exceptions.UserAccessException()
        
        db_user_module = await DBUserModuleAssignment.get_all_by(sql_driver, "org_user_role_id", org_user_role_id, exc=org_user_role_exceptions.AssignmentNotFoundException)
        module_ids = [assignment.module_id for assignment in db_user_module]
        section_ids = [record.section_id for record in db_user_module]
        section_names = []
        module_names = []
        for id in module_ids:
            module = await DBModule.get_by(sql_driver, "id", id, exc=module_exceptions.ModuleNotFoundException)
            module_names.append(module.name)
        for id in section_ids:
            section = await DBSection.get_by(sql_driver, "id", id, exc=section_exceptions.SectionNotFoundException)
            section_names.append(section.name)
        db_org_user_role = await DBOrgUserRoles.get_by(sql_driver, "id", org_user_role_id, exc=org_user_role_exceptions.NotFoundException)
        
        return UserAssignmentsResponse(
            message="displaying module sections by user role",
            org_user_role_id= db_org_user_role.id,
            org_user_role_name = db_org_user_role.name,
            user_modules= [UserAssignmentResponse(
                module_id=record,
                module_name=record1,
                section_id=record2,
                section_name=record3)
                for record,record1, record2, record3 in zip(module_ids, module_names, section_ids, section_names)]
            )
    except Exception as e:
        logging.info("error while fetching the user sections by role")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise(base_exceptions.InternalServerErrorException(detail=str(e)))
    

# @router.delete(
#     "/assignment",
#     response_model=UserAssignmentsResponse,
#     response_model_exclude_unset=True,
#     status_code=HTTPStatus.OK,
#     name="deleting module sections by user role",
#     responses={
#         **base_responses,
#     },
# )
# async def delete_user_sections_by_role(
#     org_user_role_id:int,
#     sql_driver: Database = Depends(get_sql_driver),
#     db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
# ) -> UserAssignmentsResponse:
#     try:
#         if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
#             raise user_exceptions.UserAccessException()
#         db_user_module = await DBUserModuleAssignment.get_all_by(sql_driver, "org_user_role_id", org_user_role_id, exc=org_user_role_exceptions.AssignmentNotFoundException)
#         module_ids = [assignment.module_id for assignment in db_user_module]
#         section_ids = [record.section_id for record in db_user_module]
#         section_names = []
#         module_names = []
#         for id in module_ids:
#             module = await DBModule.get_by(sql_driver, "id", id, exc=module_exceptions.ModuleNotFoundException)
#             module_names.append(module.name)
#         for id in section_ids:
#             section = await DBSection.get_by(sql_driver, "id", id, exc=section_exceptions.SectionNotFoundException)
#             section_names.append(section.name)
        
#         query = """
#         UPDATE user_module_assignments
#         SET deleted_at = :deleted_at
#         WHERE org_user_role_id = :id AND deleted_at IS NULL
#         """
#         values = {
#             "id": org_user_role_id,
#             "deleted_at": datetime.utcnow(),
#         }
#         await sql_driver.execute(query, values)

#         db_org_user_role = await DBOrgUserRoles.get_by(sql_driver, "id", org_user_role_id, exc=org_user_role_exceptions.NotFoundException)
#         return UserAssignmentsResponse(
#             message = "deleted section assignments by user role",
#             org_user_role_id= db_org_user_role.id,
#             org_user_role_name = db_org_user_role.name,
#             user_modules= [UserAssignmentResponse(
#                 module_id=record,
#                 module_name=record1,
#                 section_id=record2,
#                 section_name=record3)
#                 for record,record1, record2, record3 in zip(module_ids, module_names, section_ids, section_names)]
#             )
#     except Exception as e:
#         logging.info("error while deleting the user modules by role")
#         if isinstance(e, base_exceptions.CustomBaseException):
#             raise e
#         raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.delete(
    "/assignment/{org_user_role_id}",
    response_model=UserAssignmentResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="delete the section assigned by org user role id",
    responses={
        **base_responses,
    },
)
async def delete_user_category(
    org_user_role_id: int,
    module_id: int,
    section_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> UserAssignmentResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise user_exceptions.UserAccessException()
        
        query = """
        UPDATE user_module_assignments
        SET deleted_at = :deleted_at
        WHERE org_user_role_id = :org_user_role_id
          AND module_id = :module_id
          AND section_id = :section_id
          AND deleted_at IS NULL
        """
        values = {
            "org_user_role_id": org_user_role_id,
            "module_id": module_id,
            "section_id": section_id,
            "deleted_at": datetime.utcnow(),
        }
        await sql_driver.execute(query, values)

        # Fetch for response
        db_org_user_role = await DBOrgUserRoles.get_by(sql_driver, "id", org_user_role_id, exc=org_user_role_exceptions.NotFoundException)
        db_module = await DBModule.get_by(sql_driver, "id", module_id, exc=module_exceptions.ModuleNotFoundException)
        db_section = await DBSection.get_by(sql_driver, "id", section_id, exc=section_exceptions.SectionNotFoundException)
        
        return UserAssignmentResponse(
            message="Deleted specific section assignment",
            org_user_role_id=db_org_user_role.id,
            org_user_role_name=db_org_user_role.name,
            module_id=module_id,
            module_name=db_module.name,
            section_id=section_id,
            section_name=db_section.name
        )
    except Exception as e:
        logging.info("Error while deleting specific section assignment")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))