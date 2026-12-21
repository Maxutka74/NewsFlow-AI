from app.core.async_runner import run_asyncio
from app.core.celery_app import celery_app
from app.parser.website.website_service import collect_website_articles


@celery_app.task
def collect_website_task():
    run_asyncio(collect_website_articles())