from flask import Flask
from config import Config
from article_routes import article_bp
from search_routes import search_bp
from outlet_routes import outlets_bp
from auth_routes import auth_bp
from user_routes import user_bp
from app.db import db
from app.models import NewsOutlet, Article, ModelOutput, User, Bookmark
from app.celery_app import make_celery
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool
from sqlalchemy_utils import create_database, database_exists
from flask_cors import CORS
from flask_migrate import Migrate

def create_app():
    app = Flask(__name__)
    CORS(app)  # TODO: config CORS properly in prod

    app.config.from_object(Config)

    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"poolclass": NullPool}
    db.init_app(app)
    Migrate(app,db) #init for flask-migrate on the app.
    app.register_blueprint(article_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(outlets_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp)
    # app.config.from_object(Config)
    # db.init_app(app)
    make_celery(app)
    # create all tables on db if they don't exist
    with app.app_context():
        uri = app.config["SQLALCHEMY_DATABASE_URI"]
        engine = create_engine(uri)
        if not database_exists(engine.url):
            create_database(engine.url)
        db.create_all()
    return app
