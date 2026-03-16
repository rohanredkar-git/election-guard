from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import create_engine
from config import Config

db = SQLAlchemy()
global_engine = create_engine(Config.SQLALCHEMY_DATABASE_URI)
# no config here, pulled in from config.py in create_app() in __init__.py
