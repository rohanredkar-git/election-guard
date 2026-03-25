from celery import Celery, Task
from celery.signals import worker_process_init
from app.db import db
# from sqlalchemy.pool import NullPool


def make_celery(app):
    # NullPool — no connection reuse across forks
    # app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"poolclass": NullPool}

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
                "schedule": 3600,  # every hour
            }  # this should trigger the task on the default queue
        },
    )

    # Dispose pool in every forked worker process
    @worker_process_init.connect
    def reset_db_connections(sender=None, **kwargs):
        with app.app_context():
            db.engine.dispose()

    app.extensions["celery"] = celery
    return celery
