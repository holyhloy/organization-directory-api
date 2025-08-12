from typing import Annotated

from fastapi import Header, HTTPException
from fastapi.params import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from settings.config import settings
from src.db.session import get_session

SessionDep = Annotated[AsyncSession, Depends(get_session)]

async def verify_api_key(x_api_key: str = Header(..., alias="X-API-Key")):
    if x_api_key != settings.API_KEY.get_secret_value():
        raise HTTPException(status_code=401, detail="Invalid API Key")