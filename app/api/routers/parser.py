from fastapi import APIRouter
from fastapi.params import Depends

from app.parser.telegram.service import parse_all_telegram_sources
from app.api.dependencies import verify_api_key

router_parser = APIRouter(prefix='/parser', tags=['Parser'])

@router_parser.post('/telegram/run', dependencies=[Depends(verify_api_key)] , status_code=200)
async def telegram_parser():
    new_articles = await parse_all_telegram_sources()

    return {
        'status': True,
        'new_articles': new_articles
    }