import jwt

from flask import Blueprint,jsonify, request
from sqlalchemy import select

from app.db_access import get_article
from app.models import Article,ModelOutput
from app.db import db
from app.user import toggle_bookmark
from config import Config

article_bp = Blueprint('articles', __name__, url_prefix='/articles')

@article_bp.route('/<int:article_id>', methods=['GET'])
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

@article_bp.route('/<int:article_id>/bookmark', methods=['PUT'])
def set_bookmark(article_id):
    turnon = request.args.get("on")
    if turnon is None:
        return "Invalid input", 400
    authorisation_header = request.headers.get("Authorization")
    if authorisation_header is None:
        return "Missing authorisation token", 401
    authorisation = authorisation_header.split(" ")
    if len(authorisation) != 2 or authorisation[0] != "Bearer":
        return "Invalid authorisation token", 401
    data = None
    try:
        data = jwt.decode(authorisation[1], Config.JWT_SECRET_KEY, algorithms="HS256")
    except:
        return "Invalid authorisation token", 401
    toggle_bookmark(data["uid"], article_id, turnon)
    return "OK", 200
