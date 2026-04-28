"""
Entry point for the Celery worker process.
Initializes the Flask application to load the configuration and tasks,
then exports the Celery instance for the worker to use.
"""
from dotenv import load_dotenv
load_dotenv(".env.dev")

from app import create_app

flask_app = create_app(skip_db_init=True)
celery_app = flask_app.extensions["celery"]
