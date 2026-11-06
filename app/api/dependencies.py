import secrets

from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader

from app.core.config import API_SECRET_KEY

api_key_header = APIKeyHeader(name="x-api-key", auto_error=False)

async def verify_api_key(key: str | None = Depends(api_key_header)):
    if key is None or not secrets.compare_digest(key, API_SECRET_KEY):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key"
        )