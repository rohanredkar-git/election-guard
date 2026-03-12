from flask import Flask
from config import Config
from app.db import db
from app.models import NewsOutlet, Article, ModelOutput
from app.celery_app import make_celery


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    make_celery(app)
    # create all tables on db if they don't exist
    with app.app_context():
        db.create_all()
    return app
