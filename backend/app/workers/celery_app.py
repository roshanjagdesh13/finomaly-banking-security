"""
Celery Application Configuration
Background task processing for fraud detection and analytics
"""
from celery import Celery
from app.core.config import settings

# Create Celery app
celery_app = Celery(
    "finomaly",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        'app.workers.fraud_tasks',
        'app.workers.ml_tasks',
        'app.workers.notification_tasks',
        'app.workers.analytics_tasks',
    ]
)

# Celery configuration
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    result_expires=3600,  # 1 hour
    task_always_eager=settings.CELERY_TASK_ALWAYS_EAGER,
)

# Task routes
celery_app.conf.task_routes = {
    'app.workers.fraud_tasks.*': {'queue': 'fraud_detection'},
    'app.workers.ml_tasks.*': {'queue': 'ml_processing'},
    'app.workers.notification_tasks.*': {'queue': 'notifications'},
    'app.workers.analytics_tasks.*': {'queue': 'analytics'},
}

# Periodic tasks (Celery Beat schedule)
celery_app.conf.beat_schedule = {
    'recalculate-risk-scores': {
        'task': 'app.workers.fraud_tasks.recalculate_risk_scores',
        'schedule': 3600.0,  # Every hour
    },
    'cleanup-expired-tokens': {
        'task': 'app.workers.analytics_tasks.cleanup_expired_tokens',
        'schedule': 86400.0,  # Every day
    },
    'generate-daily-report': {
        'task': 'app.workers.analytics_tasks.generate_daily_fraud_report',
        'schedule': 86400.0,  # Every day at midnight (use crontab for specific time)
    },
    'retrain-ml-models': {
        'task': 'app.workers.ml_tasks.retrain_models',
        'schedule': 604800.0,  # Every week
    },
}

if __name__ == '__main__':
    celery_app.start()
