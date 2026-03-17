from flask import Blueprint,jsonify
from app.db_access import get_article
from app.models import Article,ModelOutput
from sqlalchemy import select
from app.db import db

article_bp = Blueprint('articles', __name__, url_prefix='/articles')

@article_bp.route('/<article_id>', methods=['GET'])
def fetch_article(article_id):
    result = get_article(article_id)
    if result is None:
        return "Article not found", 404
    return result, 200

#TODO: refactor this to work with pagnination for robustness
@article_bp.route('',methods=['GET'])
def fetch_all_articles():
    stmt = select(Article,ModelOutput).join(ModelOutput,Article.id == ModelOutput.article).order_by(Article.id.desc())
    articles = db.session.execute(stmt).all()
    print(articles)
    return jsonify([{
        "id":         a[0].id,
        "title":      a[0].title,
        "content":    a[0].content,
        "url": a[0].url,
        "score" : a[1].outputs
    } for a in articles]), 200