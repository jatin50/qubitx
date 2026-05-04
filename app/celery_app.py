from celery import Celery

celery = Celery(
    "matchwise",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
)

celery.conf.update(
    task_track_started=True,
)

celery.autodiscover_tasks(["app"])
