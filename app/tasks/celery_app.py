from celery import Celery
from app.core.config import settings

celery_app = Celery("rag_worker", include=["app.tasks.doc_processor"])

celery_app.conf.broker_url = settings.CELERY_BROKER_URL
celery_app.conf.result_backend = settings.CELERY_RESULT_BACKEND

celery_app.conf.broker_connection_retry_on_startup = True

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)