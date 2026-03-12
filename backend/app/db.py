from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
# no config here, pulled in from config.py in create_app() in __init__.py
