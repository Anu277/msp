from __future__ import annotations

from datetime import datetime, timedelta

from databases import Database
from jwt import PyJWTError, decode, encode
import random
import base64

from app.core.config import settings
from app.exceptions import token as token_exceptions
from app.models.token import BaseToken, DBToken, BaseTokenID

async def create_token(
    *,
    data: dict,
    sql_driver: Database,
    expire: int = settings.ACCESS_TOKEN_EXPIRE_MINUTES,
) -> BaseToken:
    to_encode: dict = data.copy()
    
    # Ensure the expires_at is set
    if not to_encode.get("expires_at"):
        if expire:
            to_encode["expires_at"] = datetime.utcnow() + timedelta(minutes=expire)  # Just assign the value
        else:
            to_encode["expires_at"] = datetime.utcnow() + timedelta(minutes=15)  # Just assign the value

    # Update the expires_at to be in ISO format
    to_encode["expires_at"] = to_encode["expires_at"].isoformat()
    
    # Create the JWT token
    jwt = encode(to_encode, str(settings.SECRET_KEY), algorithm=settings.ALGORITHM)
    db_token_fields = {
        "user_id": to_encode["user_id"],
        "expires_at": to_encode["expires_at"],
        "token": jwt,
    }

    db_token = DBToken(**db_token_fields)
    await db_token.save(sql_driver)

    return BaseToken(**db_token.dict())


def decode_token(token: str) -> BaseToken:
    try:
        payload: dict = decode(
            token, str(settings.SECRET_KEY), algorithms=[settings.ALGORITHM]
        )
        if 'token' in payload:
            del payload['token']
        if datetime.fromisoformat(payload.get("expires_at")) < datetime.utcnow():
            raise token_exceptions.ExpiredTokenException()
        return BaseToken(**payload, token=token)
    except PyJWTError:
        raise token_exceptions.DecodeTokenException()
