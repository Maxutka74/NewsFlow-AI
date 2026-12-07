from celery import Celery
from app.core.config import CELERY_BROKER_URL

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
)

celery_app.autodiscover_tasks(
    packages=['app.task'],
    related_name=None,
)