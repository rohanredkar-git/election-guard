from flask import Blueprint, request, jsonify
from app.models import Article,ModelOutput
from sqlalchemy import select
from app.db import db

search_bp = Blueprint('search', __name__, url_prefix='/search')
#TODO: refactor this to work with pagnination for robustness
@search_bp.route('', methods=['GET'])
def fetch_search_results():
    # search_query = request.args.get('q')
    # result = search_articles(search_query)
    # if result is not None:
    #     return jsonify(result), 200
    # return "Something went wrong", 500
    query_text = request.args.get('q', '')
    
    stmt = select(Article, ModelOutput).join(ModelOutput, Article.id == ModelOutput.article).where((Article.title.ilike(f'%{query_text}%')) | (Article.content.ilike(f'%{query_text}%'))).order_by(Article.id.desc())
    
    articles = db.session.execute(stmt).all()
    
    return jsonify([{
        "id":      a[0].id,
        "title":   a[0].title,
        "content": a[0].content,
        "url":     a[0].url,
        "score":   a[1].outputs
    } for a in articles]), 200