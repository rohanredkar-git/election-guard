# SQLAlchemy database models.
# Defines the schema for news outlets, articles, NLP analysis outputs, 
# users, and their bookmarked articles.
from app.db import db
from datetime import datetime


class NewsOutlet(db.Model):
    __tablename__ = "news_outlets"

    id = db.Column(db.String, primary_key=True)
    name = db.Column(db.String(200))
    country = db.Column(db.String(100))


class Article(db.Model):
    __tablename__ = "articles"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.Text, nullable=False)
    content = db.Column(db.Text, nullable=False)
    url = db.Column(db.String(500))
    date = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    status = db.Column(db.String(20), nullable=False, default="pending")
    llm_report = db.Column(db.Text)
    news_outlet = db.Column(db.String, db.ForeignKey("news_outlets.id"))
    topic = db.Column(db.String(200))
    hash = db.Column(db.String(64), unique=True)


class ModelOutput(db.Model):
    __tablename__ = "model_outputs"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    article = db.Column(db.Integer, db.ForeignKey("articles.id"))
    model_slug = db.Column(db.String(100))
    outputs = db.Column(db.JSON)

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password = db.Column(db.String(60))

class Bookmark(db.Model):
    __tablename__ = "bookmarks"

    user = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    article = db.Column(db.Integer, db.ForeignKey("articles.id"), primary_key=True)
