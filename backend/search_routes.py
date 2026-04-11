import logging
from flask import Blueprint, request, jsonify
from app.models import Article,ModelOutput,NewsOutlet
from sqlalchemy import select
from app.db import db

logger = logging.getLogger(__name__)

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
    # country_text = request.args.get('country', '')
    # news_provider_text = request.args.get('nProvider','')
    countries         = request.args.getlist('country[]')   # e.g. ?country=US&country=UK
    news_providers    = request.args.getlist('nProvider[]')
    logger.info(f"Search request query={query_text!r} countries={countries} providers={news_providers}")
    min_score = int(request.args.get('minScore', '0'))
    max_score = int(request.args.get('maxScore', '100'))
    sort = request.args.get('sort', 'newest')

    stmt = (
        select(Article, ModelOutput, NewsOutlet)
        .join(ModelOutput, Article.id == ModelOutput.article)
        .join(NewsOutlet, Article.news_outlet == NewsOutlet.id)
        .where(
            (ModelOutput.outputs["score"].as_float() >= min_score) &
            (ModelOutput.outputs["score"].as_float() <= max_score) &
            (
                (Article.title.ilike(f'%{query_text}%')) |
                (Article.content.ilike(f'%{query_text}%'))
            )
        )
    )

    if countries and countries != ['all'] and countries != ['']:
        stmt = stmt.where(
            NewsOutlet.country.in_(countries)
        )

    if news_providers and news_providers != ['all'] and news_providers != ['']:
        stmt = stmt.where(
            NewsOutlet.name.in_(news_providers)
        )

    if sort == "oldest":
        stmt = stmt.order_by(Article.id.asc())
    elif sort == "highest_score":
        stmt = stmt.order_by(ModelOutput.outputs["score"].as_float().desc())
    elif sort == "lowest_score":
        stmt = stmt.order_by(ModelOutput.outputs["score"].as_float().asc())
    else:
        stmt = stmt.order_by(Article.id.desc())
    # stmt = select(Article, ModelOutput).join(ModelOutput, Article.id == ModelOutput.article).where((ModelOutput.outputs["score"].as_float()>=min_score) & (ModelOutput.outputs["score"].as_float()<=max_score) & ((Article.title.ilike(f'%{query_text}%')) | (Article.content.ilike(f'%{query_text}%')))).order_by(Article.id.desc())
    
    articles = db.session.execute(stmt).all()
    logger.info(f"Search returned {len(articles)} results for query={query_text!r}")

    return jsonify([{
        "id":      a[0].id,
        "title":   a[0].title,
        "content": a[0].content,
        "url":     a[0].url,
        "score":   a[1].outputs,
        "nProvider": a[2].name
    } for a in articles]), 200