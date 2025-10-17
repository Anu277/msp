from __future__ import annotations

from datetime import datetime
from typing import Optional

from app.models.config_model import ConfigModel
from app.models.db_core_model import DBCoreModel

class BaseToken(ConfigModel):
    user_id: Optional[int] = None
    token: str
    expires_at: datetime
    type: Optional[str] = None
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    ORI: Optional[str] = None
    rank: Optional[int] = None
    email: Optional[str] = None
    authenticate: Optional[bool] = None
    
    
class DBToken(DBCoreModel, BaseToken):
    class Meta:
        table_name: str = "tokens"

class BaseTokenID(BaseToken):
    id: int
    

