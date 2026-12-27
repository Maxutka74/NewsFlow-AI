from pymongo.errors import AutoReconnect

from app.core.async_runner import run_asyncio
from app.core.celery_app import celery_app
from app.parser.website.exceptions import RETRYABLE_WEBSITE_ERRORS
from app.parser.website.website_service import collect_website_articles


@celery_app.task(
    autoretry_for=(
        AutoReconnect,
        TimeoutError,
        *RETRYABLE_WEBSITE_ERRORS
    ),
    retry_kwargs={"max_retries": 3},
    retry_backoff=10,
    retry_backoff_max=120,
    retry_jitter=True
)
def collect_website_task():
    run_asyncio(collect_website_articles(), timeout=600)