from __future__ import annotations
import logging
from http import HTTPStatus
from databases import Database
from fastapi import APIRouter, Depends
from app.core.database.sql_driver import get_sql_driver
from app.exceptions import (
    user as user_exceptions,
    base as base_exceptions
)
from app.models.exception import CustomBaseException
from app.models.user import DBUser
from app.models.org_user import DBOrgUser
from app.models.org_supervisor import DBOrgSupervisor
from app.models.org_admin import DBOrgAdmin
from app.models.bkl_super_admin import DBBKLSuperAdmin
from app.models.ln_admin import DBLNAdmin
from app.models.department import DBDepartment
from app.models.org_supervisor import DBOrgSupervisor
from app.schemas.v1.response import UserResponse
from app.core.jwt import create_token, decode_token
from datetime import datetime, timedelta
from app.core.config import settings
from jwt import encode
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
    "/token",
    status_code=HTTPStatus.OK,
    name="generate_token_by_user_id",
    responses={**base_responses},
)
async def generate_token_by_user_id(
    user_id: int,
):
    try:
        mock_users = {
            1: {
                "type": "OrgUser",
                "username": "user1",
                "first_name": "org",
                "last_name": "user",
                "ORI": "ORI001",
                "rank": 1,
                "authenticate": True,
                "email": "orguser@example.com"
            },
            2: {
                "type": "OrgSupervisor",
                "username": "user2",
                "first_name": "org",
                "last_name": "Supervisor",
                "ORI": "ORI002",
                "rank": 2,
                "authenticate": True,
                "email": "supervisor@example.com"
            },
            3: {
                "type": "OrgAdmin",
                "username": "mspadmin",
                "first_name": "MSP",
                "last_name": "Admin",
                "authenticate": True,
                "email": "orgadmin@example.com"
            },
             4: {
                "type": "LNAdmin",
                "username": "lnadmin",
                "first_name": "LN",
                "last_name": "Admin",
                "authenticate": True,
                "email": "lnadmin@example.com"
            },
             5: {
                "type": "BKLSuperAdmin",
                "username": "bkladmin",
                "first_name": "BKL",
                "last_name": "Admin",
                "authenticate": True,
                "email": "bkladmin@example.com"
             },
            **{
                i: {
                    "type": "OrgUser",
                    "username": f"user{i}",
                    "first_name": f"Org{i}",
                    "last_name": "User",
                    "ORI": f"ORI{100+i}",
                    "rank": (i % 5) + 1,
                    "authenticate": True,
                    "email": f"orguser{i}@example.com"
                } for i in range(6, 16)
            },
            **{
                i: {
                    "type": "OrgSupervisor",
                    "username": f"user{i}",
                    "first_name": f"Org{i}",
                    "last_name": "Supervisor",
                    "ORI": f"ORI{200+i}",
                    "rank": (i % 5) + 1,
                    "authenticate": True,
                    "email": f"supervisor{i}@example.com"
                } for i in range(16, 26)
            }
        }

        if user_id not in mock_users:
            raise user_exceptions.UserNotFoundException(f"Mock user for ID {user_id} not found")

        token_payload = mock_users[user_id]

        # Create a token manually without saving to DB
        expires_at = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        token_payload["expires_at"] = expires_at.isoformat()
        jwt_token = encode(token_payload, str(settings.SECRET_KEY), algorithm=settings.ALGORITHM)

        return {"token": jwt_token}

    except Exception as e:
        logging.exception(f"In /auth/token-by-id: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))

@router.post(
    "/login",
    status_code=HTTPStatus.OK,
    name="login_combined",
    responses={**base_responses},
)
async def login_user(
    token: str,
    sql_driver: Database = Depends(get_sql_driver),
):
    try:
        decoded_user = decode_token(token)
        decoded_user_dict = decoded_user.model_dump()

        decoded_user_dict.pop("token", None)

        if not decoded_user or not decoded_user.authenticate:
            raise user_exceptions.UserAccessException("Invalid or expired token")

        if decoded_user.type in ('OrgUser','OrgSupervisor'):
            db_department = await DBDepartment.get_by(sql_driver, "name", decoded_user.ORI, bypass_exc=True)
            if not db_department:
                new_department = DBDepartment(name=decoded_user.ORI, organisation_id=1)
                await new_department.save(sql_driver)
                department_id = new_department.id
            else:
                department_id = db_department.id
        db_user = await DBUser.get_by(sql_driver, 'email', decoded_user.email, bypass_exc=True)
        decoded_user=decoded_user.dict()
        if not db_user:
            new_user = DBUser(
                first_name=decoded_user['first_name'],
                last_name=decoded_user['last_name'],
                email=decoded_user['email'],
                type=decoded_user['type']
            )
            await new_user.save(sql_driver)
            user_id=new_user.id
            first_name=new_user.first_name
            last_name=new_user.last_name
            type=new_user.type
            email=new_user.email
        else:
            user_id = db_user.id
            first_name=db_user.first_name
            last_name=db_user.last_name
            type=db_user.type
            email=db_user.email

        decoded_user['user_id']=user_id

        access_token = await create_token(data=decoded_user, sql_driver=sql_driver)
        print(access_token,"token")  
        print(decoded_user['type'])
        
        match decoded_user['type']:
            case "OrgUser":
                if not db_user:
                    new_org_user = DBOrgUser(
                        department_id=department_id,
                        organisation_id=1,
                        rank=decoded_user['rank'],
                        id_username=decoded_user['username'],
                        flagged=False,
                        user_id=user_id,
                        org_user_role_id=1
                    )
                    await new_org_user.save(sql_driver)
                    rank=decoded_user['rank']
                    flagged=False
                    id_username=decoded_user['username']
                else:
                    user = await DBOrgUser.get_by(sql_driver, "user_id", user_id, exc=user_exceptions.UserNotFoundException)
                    rank=user.rank
                    flagged=user.flagged
                    id_username=user.id_username
                return UserResponse(
                    user_id=user_id,
                    rank=rank,
                    flagged=flagged,
                    first_name=first_name,
                    last_name=last_name,
                    type=type,
                    email=email,
                    id_username=id_username,
                    department_id=department_id,
                    access_token= access_token.token
                )
            
            case "OrgSupervisor":
                if not db_user:
                    new_supervisor = DBOrgSupervisor(
                        department_id=department_id,
                        organisation_id=1,
                        rank=decoded_user['rank'],
                        id_username=decoded_user['username'],
                        flagged=False,
                        user_id=user_id,
                        org_user_role_id=1
                    )
                    await new_supervisor.save(sql_driver)
                    rank=decoded_user['rank']
                    flagged=False
                    id_username=decoded_user['username']
                else:
                    user = await DBOrgSupervisor.get_by(sql_driver, "user_id", user_id, exc=user_exceptions.UserNotFoundException)
                    rank=user.rank
                    flagged=user.flagged
                    id_username=user.id_username
                return UserResponse(
                    user_id=user_id,
                    rank=rank,
                    flagged=flagged,
                    first_name=first_name,
                    last_name=last_name,
                    type=type,
                    email=email,
                    id_username=id_username,
                    department_id=department_id,
                    access_token= access_token.token
                )
            case 'OrgAdmin':
                if not db_user:
                    new_org_admin =  DBOrgAdmin(
                        user_id = user_id
                    )
                    await new_org_admin.save(sql_driver)
                else:
                    user = await DBOrgAdmin.get_by(sql_driver, "user_id", user_id, exc=user_exceptions.UserNotFoundException)
                    
                return UserResponse(
                    user_id=user_id,
                    first_name=first_name,
                    last_name=last_name,
                    type=type,
                    email=email,
                    access_token= access_token.token
                )
            case 'LNAdmin':
                if not db_user:
                    new_ln_admin = DBLNAdmin(
                        user_id = user_id
                    )
                    await new_ln_admin.save(sql_driver)
                else:
                    user = await DBLNAdmin.get_by(sql_driver, "user_id", user_id, exc=user_exceptions.UserNotFoundException)
                return UserResponse(
                    user_id=user_id,
                    first_name=first_name,
                    last_name=last_name,
                    type=type,
                    email=email,
                    access_token= access_token.token
                )
            case 'BKLSuperAdmin':
                if not db_user:
                    new_admin = DBBKLSuperAdmin(
                        user_id = user_id
                    )
                    await new_admin.save(sql_driver)
                else:
                    user = await DBBKLSuperAdmin.get_by(sql_driver, "user_id", user_id, exc=user_exceptions.UserNotFoundException)
                return UserResponse(
                    user_id=user_id,
                    first_name=first_name,
                    last_name=last_name,
                    type=type,
                    email=email,
                    access_token= access_token.token
                )

    except Exception as e:
        logging.exception(f"In /login/: {e}")
        if isinstance(e, base_exceptions.CustomBaseException):
            raise e
        raise base_exceptions.InternalServerErrorException(detail=str(e))
