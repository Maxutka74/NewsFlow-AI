from app.core.async_runner import run_asyncio
from app.core.celery_app import celery_app
from app.parser.telegram.telegram_service import collect_telegram_articles


@celery_app.task
def collect_telegram_task():
    run_asyncio(collect_telegram_articles())
