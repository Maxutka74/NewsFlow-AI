from celery import Celery
from celery.schedules import crontab

from app.core.config import CELERY_BROKER_URL
from celery.signals import worker_shutdown

from app.core.async_runner import run_asyncio, close_asyncio
from app.db.mongodb import client

celery_app = Celery(
    main='newsflow',
    broker=CELERY_BROKER_URL,
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    timezone='UTC',
    enable_utc=True,
    task_ignore_result=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        'collect-telegram-articles': {
            'task': 'app.task.telegram_task.collect_telegram_task',
            'schedule': 60 * 5,
        },
        'collect-website-articles': {
            'task': 'app.task.website_task.collect_website_task',
            'schedule': 60 * 15,
        }
    }
)

celery_app.autodiscover_tasks(
    packages=['app.task'],
    related_name=None,
)

@worker_shutdown.connect
def shutdown_worker(**kwargs):
    try:
        run_asyncio(client.close())
    finally:
        close_asyncio()