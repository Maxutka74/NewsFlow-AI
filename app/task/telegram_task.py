from pymongo.errors import AutoReconnect
from telethon.errors import ServerError

from app.core.async_runner import run_asyncio
from app.core.celery_app import celery_app
from app.parser.telegram.telegram_service import collect_telegram_articles


@celery_app.task(
    autoretry_for=(
        AutoReconnect,
        ConnectionError,
        TimeoutError,
        ServerError,
    ),
    retry_kwargs={"max_retries": 3},
    retry_backoff=10,
    retry_backoff_max=120,
    retry_jitter=True
)

def collect_telegram_task():
    run_asyncio(collect_telegram_articles(), timeout=120)
