import uuid
from datetime import datetime, timedelta

from app.core.config import settings
from app.core.jwt import create_token
from app.models.token import BaseToken

from sentence_transformers import SentenceTransformer

async def create_access_token(db_user, sql_driver) -> BaseToken:
    access_token_expires_at = datetime.utcnow() + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    access_token: BaseToken = await create_token(
        data={
            "user_id": db_user.id,
            "expires_at": access_token_expires_at,
        },
        sql_driver=sql_driver,
    )
    return access_token


class SentenceTransformerService:
    """
    A singleton service class to handle the SentenceTransformer model.
    """
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(SentenceTransformerService, cls).__new__(cls, *args, **kwargs)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        self.sentence_transformer = SentenceTransformer('all-MiniLM-L6-v2')

    def get_sentence_transformer(self):
        return self.sentence_transformer
    
def create_uuid(length: int = 8) -> str:
    return uuid.uuid4().hex[:length].upper()
