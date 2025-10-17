from __future__ import annotations

from fastapi import  Header, Depends
from databases import Database
from app.models.user import DBUserBaseToken, DBUser
from app.core.database.sql_driver import get_sql_driver
from app.models.token import BaseToken, DBToken
from app.core.jwt import decode_token


from app.exceptions import (
    token as token_exceptions,
    user as user_exceptions
)

def get_authorization_header(
    authorization: str = Header(None), required: bool = True
) -> str | None:
    if not authorization and required:
        raise token_exceptions.MissingAuthorizationTokenException()

    prefix, token = authorization.split(" ")
    if prefix.lower() != "bearer":
        raise token_exceptions.BearerTokenException()

    return token



async def fetch_db_user_from_access_token(
    sql_driver: Database = Depends(get_sql_driver),
    token: str = Depends(get_authorization_header),
) -> DBUserBaseToken:
    base_token_payload: BaseToken = decode_token(token)
    
    db_token = await DBToken.get_by(
        sql_driver,
        "token",
        base_token_payload.token,
        exc=token_exceptions.InvalidTokenException()
    )

    db_user: DBUser = await DBUser.get_by(
        sql_driver,
        "id",
        base_token_payload.user_id,
        exc=user_exceptions.UserNotFoundException(),
    )

    return DBUserBaseToken(**db_user.dict(), base_token=base_token_payload)
