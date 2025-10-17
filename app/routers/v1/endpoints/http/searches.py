import logging
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from typing import Literal
from datetime import datetime
from databases import Database
from http import HTTPStatus
from app.exceptions import (
    base as base_exceptions,
    search as search_exceptions,
    organisation as organisation_exceptions,
    section as section_exceptions,
)
from app.models.exception import CustomBaseException
from app.core.database.sql_driver import get_sql_driver
from app.services.dependencies import fetch_db_user_from_access_token
from app.models.user import DBUserBaseToken
from app.models.organisation import DBOrganisation
from app.schemas.v1.response import SuggestedSearchResponse, SuggestedSearchesResponse, SearchResponse, SearchLogsResponse, SearchLogResponse, SearchAnalyticsResponse, SearchAnalyticResponse, SearchHistoryLogsResponse, SearchHistoryLogResponse, VideoResponse
from app.schemas.v1.request import SuggestedSearchRequest
from app.models.suggested_search import DBSuggestedSearch
from app.models.section import DBSection
from app.models.search_log import DBSearchLog
from app.models.learning import DBlearning
from app.models.learning_video import DBlearningVideo
from app.models.video import DBVideo
from app.models.user_favorite import DBUserFavorites
import csv
import os
from app.core.s3client import get_s3_client, get_bucket_name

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
    "/default",
    response_model=SuggestedSearchesResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="creating multiple prompts",
    responses={
        **base_responses,
        409: {
            "description": search_exceptions.SuggestedSearchDuplicatePromptException.description,
            "model": CustomBaseException,
        }
    },
)
async def create_prompt(
    request: SuggestedSearchRequest,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> SuggestedSearchesResponse:
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise search_exceptions.SearchAccessException()

        db_organisation = await DBOrganisation.get_by(
            sql_driver,
            "id",
            request.organisation_id,
            exc=organisation_exceptions.OrganisationNotFoundException
        )
        
        db_suggested_search = await DBSuggestedSearch.get_all_by(sql_driver, "organisation_id", request.organisation_id, bypass_exc=True)
        
        created_responses = []
        
        if not db_suggested_search:

            for record in request.content:
                new_suggested_search = DBSuggestedSearch(
                    content=record.strip(),
                    organisation_id=request.organisation_id
                )
                await new_suggested_search.save(sql_driver)

                created_responses.append(SuggestedSearchResponse(
                    suggested_search_id=new_suggested_search.id,
                    content=new_suggested_search.content
                ))
            return SuggestedSearchesResponse(
                suggested_searches=created_responses,
                organisation_id=db_organisation.id,
                organisation_name=db_organisation.name
            )
        
        else:
            for record,content in zip(db_suggested_search,request.content):
                await record.update(sql_driver, content=content)

            db_suggested_search = await DBSuggestedSearch.get_all_by(sql_driver, "organisation_id", request.organisation_id, exc=search_exceptions.SuggestedSearchNotFoundException)
            
            return SuggestedSearchesResponse(
            organisation_id=db_organisation.id,
            organisation_name=db_organisation.name,
            suggested_searches=[SuggestedSearchResponse(
            suggested_search_id=record.id,
            content=record.content)
            for record in db_suggested_search])

    except Exception as e:
        logging.info('error while creating/updating the suggest search prompts')
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))



@router.get(
    "/default/{organisation_id}",
    response_model=SuggestedSearchesResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="fetching all the suggested search prompts",
    responses={
        **base_responses,
    },
)
async def fetching_prompts(
    organisation_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> SuggestedSearchesResponse:
    try:
        db_suggested_search = await DBSuggestedSearch.get_all_by(sql_driver, "organisation_id", organisation_id, exc=search_exceptions.SuggestedSearchNotFoundException)
        db_organisation = await DBOrganisation.get_by(sql_driver, "id", organisation_id, exc=organisation_exceptions.OrganisationNotFoundException)
        return SuggestedSearchesResponse(
            organisation_id=db_organisation.id,
            organisation_name=db_organisation.name,
            suggested_searches=[SuggestedSearchResponse(
                suggested_search_id=record.id,
                content=record.content,)
                for record in db_suggested_search])
    except Exception as e:
        logging.info("error in fecthing the suggested search prompts")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))



@router.get(
    "/",
    response_model=SearchResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="search sections",
    responses={
        **base_responses,
        409: {
            "description":search_exceptions.SuggestedSearchDuplicatePromptException.description,
            "model": CustomBaseException,
        }
    },
)
async def search_sections(
    query: str,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
    s3_client=Depends(get_s3_client)
) -> SearchResponse:
    try:
        related_sections = await DBSection.search_by(sql_driver, db_user_base_token.id, query,  exc=section_exceptions.NoResultsFoundException)

        search_log = DBSearchLog(
            user_id=db_user_base_token.id,
            question=query
        )
        await search_log.save(sql_driver)

        results = []
        for section in related_sections:
            video_data = None
            favorite = False

            if section.type == 'learning':
                learning = await DBlearning.get_by(sql_driver, "section_id", section.id, bypass_exc=True)
                if learning:
                    learning_video = await DBlearningVideo.get_by(sql_driver, "learning_id", learning.id, bypass_exc=True)
                    if learning_video:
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
                            video_data = VideoResponse(
                                id=video.id,
                                link=video_link,
                                transcript=video.transcript,
                                duration=video.duration,
                                thumbnail_link=thumbnail_link
                            )

            db_favorites = await DBUserFavorites.get_all_by(sql_driver, "section_id", section.id, bypass_exc=True)
            if db_favorites:
                for record in db_favorites:
                    if record.user_id == db_user_base_token.id:
                        favorite = True
                        break

            results.append({
                "section_id": section.id,
                "name": section.name,
                "description": section.description,
                "tags": section.tags,
                "module_id": section.module_id,
                "type": section.type,
                "module_name": section.module_name,
                "views": section.views,
                "status": section.is_complete,
                "video": video_data,
                "favorite": favorite
            })

        return SearchResponse(results=results)
    except Exception as e:
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

@router.get(
    "/logs",
    response_model=SearchLogsResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="get search counts",
    responses={
        **base_responses
    },
)
async def search_section_logs(
    per_page: int = 10,
    page: int = 1,
    timeframe: Literal['1_year','6_months','1_month'] | None = None,
    sort_by: Literal['searches', 'question'] | None = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> SearchLogsResponse:
    try:
        search_logs = await DBSearchLog.get_count(sql_driver=sql_driver,
                                                    timeframe=timeframe,
                                                    per_page=per_page,
                                                    page=page,
                                                    sort_by=sort_by,
                                                    exc=search_exceptions.SearchLogNotFoundException
                                                )

        return SearchLogsResponse(
            results=[SearchLogResponse(
                searches=search_log.searches,
                question=search_log.question
            ) for search_log in search_logs]
        )
    
    except Exception as e:
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    

@router.get(
    "/analytics",
    response_model=SearchAnalyticsResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="search analytics",
    responses={
        **base_responses
    },
)
async def get_search_analytics(
    module_id: int | None = None,
    section_name: str | None = None,
    timeframe: str | None = None,
    per_page: int = 10,
    page: int = 1,
    sort_by: Literal['click_through', 'module_name', 'section_name', 'section_id', 'module_id'] | None = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> SearchAnalyticsResponse:
    if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
        raise search_exceptions.SearchAccessException()
    try:
        search_analytics = await DBSearchLog.get_analytics(
            sql_driver,
            module_id=module_id,
            section_name=section_name,
            timeframe=timeframe,
            per_page=per_page,
            page=page,
            sort_by=sort_by,
            exc=search_exceptions.SearchLogNotFoundException
        )

        print(f"Search Analytics: {search_analytics}")

        return SearchAnalyticsResponse(
            results=[SearchAnalyticResponse(
                click_through=search_analytic.click_through,
                module_name=search_analytic.module_name,
                section_name=search_analytic.section_name,
                section_id=search_analytic.section_id,
                type=search_analytic.type,
                module_id=search_analytic.module_id
            ) for search_analytic in search_analytics]
        )
    
    except Exception as e:
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    
@router.get(
    "/user-logs",
    response_model=SearchHistoryLogsResponse,
    response_model_exclude_unset=True,
    status_code=HTTPStatus.OK,
    name="get user search logs",
    responses={
        **base_responses
    },
)
async def get_user_search_logs(
    user_id: int | None = None,
    per_page: int = 10,
    page: int = 1,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
) -> SearchHistoryLogsResponse:
    try:
        if user_id is None:
            user_id = db_user_base_token.id
        
        if user_id != db_user_base_token.id and db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise search_exceptions.SearchAccessException()
        
        q = """
            SELECT question, GREATEST(created_at, updated_at) as last_updated
            FROM search_logs
            where user_id = :user_id
            order by last_updated desc
        """
        search_logs = await sql_driver.fetch_all(q,{"user_id":user_id})

        return SearchHistoryLogsResponse(
            user_id=user_id,
            history=[SearchHistoryLogResponse(
                question=search_log.question,
                last_updated=search_log.last_updated
            ) for search_log in search_logs]
        )
    
    except Exception as e:
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    
@router.get(
    "/analytics/download",
    response_class=FileResponse,
    status_code=HTTPStatus.OK,
    name="download search analytics",
    responses={
        **base_responses,
        404: {
            "description": search_exceptions.SearchLogNotFoundException.description,
            "model": CustomBaseException,
        }
    },
)
async def download_search_analytics(
    module_id: int | None = None,
    section_name: str | None = None,
    timeframe: str | None = None,
    sort_by: Literal['click_through', 'module_name', 'section_name', 'section_id', 'module_id'] | None = None,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
):
    try:
        if db_user_base_token.type not in ('LNAdmin', 'BKLSuperAdmin', 'OrgAdmin'):
            raise search_exceptions.SearchAccessException()
        
        search_analytics = await DBSearchLog.get_analytics(
            sql_driver,
            module_id=module_id,
            section_name=section_name,
            timeframe=timeframe,
            sort_by=sort_by,
            download=True,
            exc=search_exceptions.SearchLogNotFoundException
        )

        file_path = "/tmp/search_analytics.csv"

        # Create the CSV file
        with open(file_path, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            
            # Write the header row
            writer.writerow(["Click Through", "Module Name", "Section Name", "Section ID", "Module ID"])
            
            # Write the data rows
            for search_analytic in search_analytics:
                writer.writerow([
                    search_analytic.click_through,
                    search_analytic.module_name,
                    search_analytic.section_name,
                    search_analytic.section_id,
                    search_analytic.module_id
                ])
        
        return FileResponse(file_path, media_type='text/csv', filename='search_analytics.csv')
    
    except Exception as e:
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))