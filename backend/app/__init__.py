from flask import Flask
from config import Config
from article_routes import article_bp
from search_routes import search_bp
from app.db import db
from app.models import NewsOutlet, Article, ModelOutput
from app.celery_app import make_celery
from sqlalchemy import create_engine
# from sqlalchemy.pool import NullPool
from sqlalchemy_utils import create_database, database_exists
from flask_cors import CORS


def create_app():
    app = Flask(__name__)
    CORS(app)#TODO: config CORS properly in prod
    app.register_blueprint(article_bp)
    app.register_blueprint(search_bp)
    app.config.from_object(Config)
    # app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"poolclass": NullPool}
    db.init_app(app)
    make_celery(app)
    # create all tables on db if they don't exist
    with app.app_context():
        uri = app.config['SQLALCHEMY_DATABASE_URI']
        engine = create_engine(uri)
        if not database_exists(engine.url):
            create_database(engine.url)
        db.create_all()
    return app
