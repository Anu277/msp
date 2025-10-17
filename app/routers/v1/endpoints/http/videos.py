from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from typing import Optional
from app.models.video import DBVideo
from app.models.db_core_model import Database
from app.core.database.sql_driver import get_sql_driver
from app.services.dependencies import fetch_db_user_from_access_token
from app.models.user import DBUserBaseToken
from app.models.learning_video import DBlearningVideo
from app.models.scenario_video import DBScenarioVideo
from app.models.section import DBSection
from app.models.learning import DBlearning
from app.exceptions import (
    base as base_exceptions,
    video as video_exceptions,
    section as section_exceptions,
)
from app.models.exception import CustomBaseException
from app.schemas.v1.response import VideoResponse
import logging
import requests
from app.services.utils import create_uuid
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

router = APIRouter()

@router.get(
    "/download/{section_id}",
    response_class=FileResponse,
    status_code=200,
    name="download video",
    responses={
        **base_responses,
        401: {
            "description": base_exceptions.UnauthorizedException.description,
            "model": CustomBaseException,
        },
        404: {
            "description": video_exceptions.VideoNotFoundException.description,
            "model": CustomBaseException,
        },
    },
)
async def download_video(
    section_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
    s3_client=Depends(get_s3_client)
):
    try:
        section = await DBSection.get_by(sql_driver, 'id', section_id, exc=section_exceptions.SectionNotFoundException)
        if section.type=='learning':
            learning_details = await DBlearning.get_by(sql_driver, 'section_id', section_id, exc=section_exceptions.learningNotFoundException)
            learning = await DBlearningVideo.get_by(sql_driver, 'learning_id', learning_details.id, exc=section_exceptions.learningVideoNotFoundException)
            video = await DBVideo.get_by(sql_driver, 'id', learning.video_id, exc=video_exceptions.VideoNotFoundException)
        
        if not video.link:
            raise video_exceptions.VideoNotFoundException("Video link not found")

        key = video.link

        obj = s3_client.get_object(Bucket=get_bucket_name(), Key=key)
        
        return StreamingResponse(
            obj["Body"],
            media_type="video/mp4",
            headers={"Content-Disposition": f"attachment; filename={key.split('/')[-1]}"},
        )
    except Exception as e:
        logging.info("error while downloading the video")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    
@router.post(
    "/",
    response_model=VideoResponse,
    status_code=201,
    name="create video",
    responses={
        **base_responses,
        401: {
            "description": base_exceptions.UnauthorizedException.description,
            "model": CustomBaseException,
        },
        404: {
            "description": video_exceptions.VideoNotFoundException.description,
            "model": CustomBaseException,
        },
    },
)
async def create_video(
    video_file: UploadFile = File(...),
    thumbnail: UploadFile = File(...),
    transcript: str = Form(...),
    captions: UploadFile = File(...),
    duration: int = Form(...),
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
    s3_client=Depends(get_s3_client),
):
    try:
        if db_user_base_token.type not in  ('BKLSuperAdmin'):
            raise base_exceptions.UnauthorizedException("User not authorized to create video")
        
        #placeholder code to convert srt file to vtt file
        srt_data = (await captions.read()).decode("utf-8")
        vtt_content = "WEBVTT\n\n" + srt_data.replace(",", ".")
        print(vtt_content)

        #TODO: upload the video file and thumbnail to s3

        if not (video_file.filename.endswith((".mp4"))):
            raise video_exceptions.InvalidVideoFileExtensionException()
        if not (thumbnail.filename.endswith((".jpg", ".jpeg", ".png"))):
            raise video_exceptions.InvalidThumbnailFileExtensionException()
        if not (captions.filename.endswith((".srt"))):
            raise video_exceptions.InvalidCaptionsFileExtensionException()

        # Validate file size
        # file_size = len(await video_file.read())
        # if file_size > 5 * 1024 * 1024: # 5MB
        #     raise video_exceptions.FileSizeTooLargeException()

        # Ensure the file pointer is reset after reading its size
        video_file.file.seek(0)
        thumbnail.file.seek(0)
        captions.file.seek(0)

        uuid = create_uuid()

        video_key = f"videos/{uuid}_{video_file.filename}"
        thumb_key = f"thumbnails/{uuid}_{thumbnail.filename}"
        captions_key = f"captions/{uuid}_{captions.filename.replace('.srt', '.vtt')}"

        s3_client.put_object(Bucket=get_bucket_name(), Key=video_key, Body=video_file.file, ContentType=video_file.content_type)
        print("uploaded video successfully")
        s3_client.put_object(Bucket=get_bucket_name(), Key=thumb_key, Body=thumbnail.file, ContentType=thumbnail.content_type)
        print("uploaded thumbnail successfully")
        s3_client.put_object(Bucket=get_bucket_name(), Key=captions_key, Body=vtt_content.encode("utf-8"), ContentType="text/vtt")
        print("uploaded captions successfully")

        video = DBVideo(
            link=video_key,
            transcript=transcript,
            captions_link=captions_key,
            duration=duration,
            thumbnail_link=thumb_key,
        )
        await video.save(sql_driver)

        return VideoResponse(
            id=video.id,
            link=video.link,
            transcript=video.transcript,
            captions_link=video.captions_link,
            duration=video.duration,
            thumbnail_link=video.thumbnail_link
        )
    except Exception as e:
        logging.info(f"error while saving the video: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))


@router.patch(
    "/",
    response_model=VideoResponse,
    status_code=201,
    name="update video",
    responses={
        **base_responses,
        401: {
            "description": base_exceptions.UnauthorizedException.description,
            "model": CustomBaseException,
        },
        404: {
            "description": video_exceptions.VideoNotFoundException.description,
            "model": CustomBaseException,
        },
    },
)
async def update_video(
    id: int,
    video_file: Optional[UploadFile] = File(default=None),
    thumbnail: Optional[UploadFile] = File(default=None),
    transcript: Optional[str] = Form(default=None),
    captions: Optional[UploadFile] = File(default=None),
    duration: Optional[int] = Form(default=None),
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token),
):
    try:
        if db_user_base_token.type not in  ('BKLSuperAdmin'):
            raise base_exceptions.UnauthorizedException("User not authorized to create video")
        
        db_video = await DBVideo.get_by(sql_driver, "id", id, exc=video_exceptions.VideoNotFoundException)
        
        #TODO: upload the video file and thumbnail to s3
        
        if video_file:
            db_video.link=video_file.filename
            db_video.duration=duration
        if thumbnail:
            db_video.thumbnail_link=thumbnail.filename
        if transcript:
            db_video.transcript=transcript
        if captions:
            db_video.captions_link = captions.filename
        
        await db_video.update(sql_driver)

        return VideoResponse(
            id=db_video.id,
            link=db_video.link,
            transcript=db_video.transcript,
            captions_link=db_video.captions_link,
            duration=db_video.duration,
            thumbnail_link=db_video.thumbnail_link
        )
    except Exception as e:
        logging.info(f"error while saving the video: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))



## EXTRA ENDPOINTS
    
@router.delete("/{video_id}", response_model=VideoResponse)
async def delete_video(
    video_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
):
    try:
        if db_user_base_token.type not in  ('BKLSuperAdmin'):
            raise base_exceptions.UnauthorizedException("User not authorized to create video")
        
        video = await DBVideo.get_by(sql_driver, 'id', video_id, exc=video_exceptions.VideoNotFoundException)
        await video.delete()
        return JSONResponse(content={"message": "Video deleted successfully"}, status_code=200)
    
    except Exception as e:
        logging.info("error while creating the prompt")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
    

@router.get("/{learning_id}")
async def get_video(
    learning_id: int,
    sql_driver: Database = Depends(get_sql_driver),
    db_user_base_token: DBUserBaseToken = Depends(fetch_db_user_from_access_token)
):
    try:
        learning = await DBlearningVideo.get_by(sql_driver, 'learning_id', learning_id, exc=section_exceptions.SectionNotFoundException)
        video_id = learning.video_id
        video = await DBVideo.get_by(sql_driver, 'id', video_id, exc=video_exceptions.VideoNotFoundException)

        return VideoResponse(
            id=video.id,
            # description=video.description,
            link=video.link,
            transcript=video.transcript,
            captions_link=video.captions_link,
            duration=video.duration,
            thumbnail_link=video.thumbnail_link
        )
    except Exception as e:
        logging.info("error while fetching the video")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))