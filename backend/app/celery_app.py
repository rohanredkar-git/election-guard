from celery import Celery, Task


def make_celery(app):
    class FlaskTask(Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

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
    app.extensions["celery"] = celery
    return celery
