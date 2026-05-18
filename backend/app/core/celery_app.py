from celery import Celery

from .config import settings

celery_app = Celery(
    "apex_ai_forex_trader",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.autodiscover_tasks(["app.scheduler"]) 

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "evaluate-universe-every-5-minutes": {
            "task": "strategy.evaluate_universe",
            "schedule": 300.0,
        },
        "sync-positions-every-minute": {
            "task": "execution.sync_positions",
            "schedule": 60.0,
        },
    },
)
