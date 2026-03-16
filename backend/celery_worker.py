from dotenv import load_dotenv
load_dotenv(".env.dev")

from app import create_app

flask_app = create_app()
celery_app = flask_app.extensions["celery"]