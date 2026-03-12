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
