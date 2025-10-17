import logging
from http import HTTPStatus
from datetime import datetime as std_datetime
from databases import Database
from fastapi import APIRouter, Depends
from typing import List
import random
from app.core.database.sql_driver import get_sql_driver
from app.exceptions import (
    base as base_exceptions,
    section as section_exceptions,
    activity as activity_exceptions,
    user as user_exceptions,
)
from app.models.exception import CustomBaseException
from app.models.user import DBUser
from app.models.org_supervisor import DBOrgSupervisor
from app.models.user import DBUserBaseToken
from app.models.learning import DBlearning
from app.models.learning_video import DBlearningVideo
from app.models.video import DBVideo
from app.models.user_activity_log import DBUserActivityLog
from app.models.section import DBSection
from app.models.org_user import DBOrgUser
from app.models.user_module_assignment import DBUserModuleAssignment
from app.models.module import DBModule
from app.schemas.v1.request import (
    UserActivityLogRequest,
    UserActivityLogsRequest
)
from app.schemas.v1.response import UserActivityLogResponse, UserActivityLogsResponse, UserActivityResponse, UserActivityProgressResponse, UserActivityFrequentsResponse, UserActivityFrequentResponse, UserActivityHistoryResponse, UserActivityHistoriesResponse, FeaturedSections, FeaturedSectionsResponse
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

    
@router.post(
    "/log",
    response_model=UserActivityLogResponse | None,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="adding progress of the section",
    responses={
        **base_responses,
    },
)
async def adding_section_progress(
    request: UserActivityLogRequest,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserActivityLogResponse | None:
    try:
        user_id = db_user_base_token.id
        if db_user_base_token.type == 'OrgUser':
            db_user = await DBOrgUser.get_by(sql_driver, "user_id", db_user_base_token.id, exc=user_exceptions.UserNotFoundException)
        elif db_user_base_token.type == 'OrgSupervisor':
            db_user = await DBOrgSupervisor.get_by(sql_driver, "user_id", user_id, exc=user_exceptions.UserNotFoundException)

        db_roles = await DBUserModuleAssignment.get_all_by(sql_driver, "section_id", request.section_id, exc=section_exceptions.SectionNotFoundException)
        flag=False
        for record in db_roles:
            if db_user.org_user_role_id==record.org_user_role_id:
                flag=True
        if flag==False:
            return None
        
        # if section type is learning
        if request.video_id and request.completed_duration:
            db_section = await DBSection.get_by(sql_driver, "id", request.section_id, exc=section_exceptions.SectionNotFoundException)
            db_learning = await DBlearning.get_by(sql_driver, "section_id", request.section_id, exc=section_exceptions.learningNotFoundException)
            db_learning_video = await DBlearningVideo.get_by(sql_driver, "id", db_learning.id)
            db_video = await DBVideo.get_by(sql_driver, "id", db_learning_video.video_id)
            progress_value = (request.completed_duration/db_video.duration)*100

        # if section type is scenario
        elif request.page:
            db_section = await DBSection.get_by(sql_driver, "id", request.section_id, exc=section_exceptions.SectionNotFoundException)
            if request.page==2:
                progress_value = 50 
            elif request.page==3:
                progress_value = 100
            else:
                progress_value = 0
        
        db_user_activity_log = await DBUserActivityLog.get_by_filter(sql_driver, "user_id", db_user_base_token.id, "section_id", request.section_id, bypass_exc=True)

        # if section progress already in user activity log table
        if db_user_activity_log:
            if db_user_activity_log.progress==100 or progress_value==100: 
                update_activity_log = {
                    "progress": 100,
                    "views": db_user_activity_log.views+1
                }
            else:
                if db_user_activity_log.progress>progress_value:
                    update_activity_log = {
                        "progress": db_user_activity_log.progress
                    }
                else:
                    update_activity_log = {
                        "progress": progress_value
                    }

            await db_user_activity_log.update(sql_driver, **update_activity_log)
            return UserActivityLogResponse(
                user_id=user_id,
                section_id=request.section_id,
                section_name=db_section.name,
                progress=db_user_activity_log.progress,
                views=db_user_activity_log.views
            )
        # new record for section progress in user activity log
        else:
            if progress_value==100:
                views=1
            else:
                views=0
            new_user_activity_log = DBUserActivityLog(
                user_id=user_id,
                section_id=request.section_id,
                progress=progress_value,
                views=views
            )
            await new_user_activity_log.save(sql_driver)
            return UserActivityLogResponse(
                user_id=user_id,
                section_id=request.section_id,
                section_name=db_section.name,
                progress=new_user_activity_log.progress,
                views=new_user_activity_log.views,
            )
    except Exception as e:
        logging.info("error while adding or updating the progress of section based on user id")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

    
@router.get(
    "/progress",
    response_model=UserActivityProgressResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetching progress by user id",
    responses={
        **base_responses,
    },
)
async def get_progress(
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserActivityProgressResponse:
    try:
        if db_user_base_token.type not in ('OrgUser', 'OrgSupervisor'):
            return UserActivityProgressResponse(
                progress=0
            )
        user_id = db_user_base_token.id
        user = await DBUser.get_by(sql_driver, "id", user_id, exc=user_exceptions.UserNotFoundException)
        latest_log_query = """
            SELECT GREATEST(MAX(created_at), MAX(updated_at)) AS completed_date
            FROM user_activity_logs 
            WHERE user_id = :user_id
        """
        result = await sql_driver.fetch_one(latest_log_query, {"user_id": user_id})
        print(result['completed_date'])
        completed_date = result["completed_date"] if result else None

        db_activity = await DBUserActivityLog.get_all_by(sql_driver, "user_id", user_id, bypass_exc=True)
        if db_user_base_token.type == 'OrgUser':
            db_user = await DBOrgUser.get_by(sql_driver, "user_id", user_id, exc=user_exceptions.UserNotFoundException)
        elif db_user_base_token.type == 'OrgSupervisor':
            db_user = await DBOrgSupervisor.get_by(sql_driver, "user_id", user_id, exc=user_exceptions.UserNotFoundException)
        db_section_assignment = await DBUserModuleAssignment.get_all_by(sql_driver, "org_user_role_id", db_user.org_user_role_id, bypass_exc=True)
        print(len(db_section_assignment))
        progress=0
        for record in db_activity:
            progress+=record.progress
        if len(db_section_assignment)>0:
            progress=progress//len(db_section_assignment)
        if progress==100:
            return UserActivityProgressResponse(
                firstName=user.first_name,
                lastName=user.last_name,
                progress=progress,
                completed_date=completed_date
            )
        else:
            return UserActivityProgressResponse(
                firstName=user.first_name,
                lastName=user.last_name,
                progress=progress
            )
    except Exception as e:
        logging.info("error while getting progress of user")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    
            
@router.get(
    "/frequent",
    response_model=UserActivityFrequentResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetching frequent resources",
    responses={
        **base_responses,
    },
)
async def frequent_resources(
    type: str,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserActivityFrequentResponse:
    try:
        user_id = db_user_base_token.id
        base_query = """
            SELECT s.id, s.name, s.module_id, s.type, COUNT(vl.id) AS views
            FROM sections AS s
            LEFT JOIN view_logs vl 
                ON vl.section_id = s.id AND vl.user_id = :user_id
            WHERE 1=1
        """

        values = {"user_id": user_id}

        if type != 'all':
            base_query += " AND s.type = :type"
            values["type"] = type

        base_query += """
            GROUP BY s.id, s.name, s.module_id, s.type
            HAVING COUNT(vl.id) > 0
            ORDER BY views DESC
        """

        results = await sql_driver.fetch_all(base_query, values)

        if not results:
            return UserActivityFrequentResponse(user_id=user_id, frequent=[])

        module_ids = list({record["module_id"] for record in results})
        modules = await DBModule.get_all_in(sql_driver, "id", module_ids)
        module_lookup = {m.id: m.name for m in modules}

        frequent = [
            UserActivityFrequentsResponse(
                module_name=module_lookup.get(record["module_id"], "Unknown Module"),
                section_name=record["name"],
                views=record["views"],
                section_id=record['id'],
                type=record['type']
            )
            for record in results
        ]
        return UserActivityFrequentResponse(user_id=user_id, frequent=frequent)
    except Exception as e:
        logging.info("error while getting frequent resources of user")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    
    
@router.get(
    "/history",
    response_model=UserActivityHistoriesResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="user watch history",
    responses={
        **base_responses,
    },
)
async def watch_history(
    per_page: int = 10,
    page: int = 1,
    sorted_by: str = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserActivityHistoriesResponse:
    try:
        query = """
            select distinct on (s.id)
            s.id as section_id, s.name as section_name, s.type as type, m.name as module_name, a.updated_at from sections as s
            join view_logs as a
            on s.id=a.section_id and a.user_id = :user_id
            join modules as m
            on s.module_id=m.id
            """
        values= {"user_id": db_user_base_token.id}
        if sorted_by:
            if sorted_by=='section':
                query+=" order by s.id, s.name"
            elif sorted_by=='module':
                query+=" order by s.id, m.name"
        else:
            query += " order by s.id, a.updated_at desc"
        
        results = await sql_driver.fetch_all(query, values)

        history = [
        UserActivityHistoryResponse(
            module_name=record['module_name'],
            section_id=record['section_id'],
            section_type=record['type'],
            section_name=record["section_name"],
            date=record["updated_at"]
        )
        for record in results
        ]

        return UserActivityHistoriesResponse(user_id=db_user_base_token.id, history=history)
    
    except Exception as e:
        logging.info("error while getting history of user")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    

def daily_random_modules(modules: List[dict], count: int = 3) -> List[dict]:
    today = std_datetime.utcnow()
    seed = int(today.strftime("%Y%m%d"))
    random.seed(seed)
    return random.sample(modules, min(count, len(modules)))

@router.get(
    "/featured", 
    response_model=FeaturedSectionsResponse,
    response_model_exclude_unset=True,
    name="training hub page featured modules",
    status_code=HTTPStatus.OK,
    responses={
        **base_responses,
    },
)
async def get_featured_sections(
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> FeaturedSectionsResponse:
    try:
        flag=True
        user_id = db_user_base_token.id
        if db_user_base_token.type == 'OrgUser':
            db_user = await DBOrgUser.get_by(sql_driver, "user_id", db_user_base_token.id, exc=user_exceptions.UserNotFoundException)
            role_id = db_user.org_user_role_id
        elif db_user_base_token.type == 'OrgSupervisor':
            db_supervisor = await DBOrgSupervisor.get_by(sql_driver, "user_id", db_user_base_token.id, exc=user_exceptions.UserNotFoundException)
            role_id = db_supervisor.org_user_role_id
        else:
            flag=False
        
        sections = []

        if flag:
            query = """
                SELECT s.id AS section_id, s.name AS section_name, m.id AS module_id, m.name AS module_name, s.type as type
                FROM sections s
                JOIN user_module_assignments uma
                    ON uma.section_id = s.id
                LEFT JOIN modules m 
                    ON m.id = s.module_id
                LEFT JOIN user_activity_logs ual ON s.id = ual.section_id 
                    AND ual.user_id = :user_id 
                WHERE uma.org_user_role_id = :role_id AND (ual.deleted_at IS NULL OR ual.id IS NULL) AND m.deleted_at IS NULL AND s.deleted_at IS NULL
                    AND (ual.progress < 100)
            """
            values = {"user_id": user_id, "role_id": role_id}
            resume_modules = await sql_driver.fetch_all(query, values)
            sections.extend([
                FeaturedSections(
                    section_id=m["section_id"],
                    section_name=m["section_name"],
                    module_id=m["module_id"],
                    module_name=m["module_name"],
                    type="resume_learning",
                    section_type=m['type']
                )
                for m in resume_modules
            ])

            query = """ 
                SELECT 
                s.id AS section_id,
                s.name AS section_name,
                s."order" AS order,
                s.type AS type,
                m.id as module_id,
                m.name AS module_name
                FROM sections s
                JOIN user_module_assignments uma 
                    ON uma.section_id = s.id
                LEFT JOIN modules m 
                    ON m.id = s.module_id
                WHERE uma.org_user_role_id = :role_id and s.deleted_at IS NULL and m.deleted_at IS NULL
                AND s.id NOT IN (
                    SELECT section_id
                    FROM user_activity_logs
                    WHERE user_id = :user_id AND progress = 100 OR progress > 0
                )
                ORDER BY s."order"
                LIMIT 1
            """

            next_up_modules = await sql_driver.fetch_all(query, values)
            print(next_up_modules)
            sections.extend([
                FeaturedSections(
                    section_id=m["section_id"],
                    section_name=m["section_name"],
                    module_id=m["module_id"],
                    module_name=m["module_name"],
                    type="next_up",
                    section_type=m['type']
                )
                for m in next_up_modules
            ])

        query = """
            SELECT s.id AS section_id, s.name AS section_name, m.id AS module_id, m.name AS module_name, s.type as type
            FROM modules m
            JOIN sections s ON m.id = s.module_id
            WHERE s.deleted_at IS NULL AND m.deleted_at IS NULL
        """
        all_modules = await sql_driver.fetch_all(query)
        print(len(all_modules))
        if len(all_modules) < 3:
            logging.warning(f"Only {len(all_modules)} sections available for refresher")
        refresher_modules = daily_random_modules(all_modules, count=3)
        sections.extend([
            FeaturedSections(
                section_id=m["section_id"],
                section_name=m["section_name"],
                module_id=m["module_id"],
                module_name=m["module_name"],
                type="refresher",
                section_type=m['type']
            )
            for m in refresher_modules
        ])
        return FeaturedSectionsResponse(sections=sections)

    except Exception as e:
        logging.error(f"Error in get_featured_sections: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    


    
## EXTRA ENDPOINTS

@router.get(
    "/log",
    response_model=UserActivityLogsResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetching user activity progress",
    responses={
        **base_responses,
    },
)     
async def fetching_user_progress(
    request: UserActivityLogsRequest,
    sorted_by: str = None,
    sql_driver: Database  = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
) -> UserActivityLogsResponse:
    try:
        if db_user_base_token.type not in  ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin', 'OrgSupervisor'):
            raise activity_exceptions.ActivityAccessException()
        
        results = await DBUserActivityLog.fetch_activity(
            sql_driver,
            flagged=request.flagged,
            sorted_by=sorted_by)

        return UserActivityLogsResponse(
            logs = [UserActivityResponse(
                users_name=f"{record['last_name']} {record['first_name']}",
                department=record["department"],
                role=record["role"],
                progress=record["progress"])
                for record in results
            ]
        )
    except Exception as e:
        logging.info("erroe while fetching the user activity logs")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

    
@router.delete(
    "/log",
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="deleting progress of modules based on user id",
    responses={
        **base_responses,
    },
)
async def delete_sections_progress(
    user_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
):
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin', 'OrgSupervisor'):
            raise activity_exceptions.ActivityAccessException()

        await DBUserActivityLog.get_all_by(sql_driver, "user_id", user_id, exc=activity_exceptions.NoActivityLogFoundException)

        query = """
        UPDATE user_activity_logs
        SET deleted_at = :deleted_at
        WHERE user_id = :user_id AND deleted_at IS NULL
        """
        values = {
            "user_id": user_id,
            "deleted_at": std_datetime.utcnow(),
        }
        await sql_driver.execute(query, values)
            
        return "deleted user section assignments by user id"
    
    except Exception as e:
        logging.info("error while deleting the sections in user activity logs table")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.delete(
    "/log/{section_id}",
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name=" delete progress of user by section id",
    responses={
        **base_responses,
    },
)
async def delete_section_progress(
    user_id: int,
    section_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
):
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin', 'OrgSupervisor'):
            raise activity_exceptions.ActivityAccessException()
    
        await DBUserActivityLog.get_all_by(sql_driver, "section_id", section_id, exc=activity_exceptions.NoActivityLogFoundException)

        query = """
        UPDATE user_activity_logs
        SET deleted_at = :deleted_at
        WHERE user_id = :user_id AND section_id = :section_id AND deleted_at IS NULL
        """
        values = {
            "user_id": user_id,
            "section_id": section_id,
            "deleted_at": std_datetime.utcnow(),
        }
        await sql_driver.execute(query, values)
        
        return "deleted user section assignment by user id and module id"
    
    except Exception as e:
        logging.info("error while deleting the section progress in user activity logs table")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))