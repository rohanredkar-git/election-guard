# Celery application factory.
# Configures the Celery instance with Flask application context,
# setting up brokers, backends, task queues, and periodic schedules.
import os
from celery import Celery, Task
from app.db import db

def make_celery(app):
    class FlaskTask(Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                db.session.remove()  # clean up before running
                try:
                    return self.run(*args, **kwargs)
                finally:
                    db.session.remove()  # clean up after task finishes
            

    celery = Celery(app.import_name, task_cls=FlaskTask)
    celery.conf.update(
        broker_url=app.config["CELERY_BROKER_URL"],
        result_backend=app.config["CELERY_RESULT_BACKEND"],
        include=["app.tasks.ingest", "app.tasks.nlp"],
        task_queues={
            "ingestion": {},
            "nlp": {},
        },
        task_default_queue="ingestion",
        beat_schedule={
            "fetch-articles-hourly": {
                "task": "app.tasks.ingest.ingest_data",
                "schedule": int(os.getenv("INGEST_SCHEDULE_SECONDS", 3600)),
            }  # this should trigger the task on the default queue
        },
    )
    app.extensions["celery"] = celery
    return celery
