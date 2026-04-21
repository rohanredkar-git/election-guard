import logging
from flask import Blueprint, request, jsonify
from app.models import Article,ModelOutput,NewsOutlet
from sqlalchemy import select, func
from app.db import db

logger = logging.getLogger(__name__)

search_bp = Blueprint('search', __name__, url_prefix='/search')
@search_bp.route('', methods=['GET'])
def fetch_search_results():
    """
    Search for an article given a number of parameters
    query parameters:
        q (string): string which matches a title or article body
        country (list<string>): list of article countries of origin
        nProvider (list<string>): list of article news provider sources
        minScore (integer): the minimum overall score of articles to be found
        maxScore (integer): the maximum overall score of articles to be found
        sort (string): strategy to sort articles by
        page (integer): the page number given 10 articles per page
    responses:
        200:
            - description: retrieval successful, returns json object containing a list of article details
            - response body:
                - application/json:
                    - schema: {
                        page (integer): the page number
                        per_page (integer): the number of articles on this page
                        total (integer): total number of articles matching search parameters
                        results (list<object>):
                            - description: list containing article details of search results corresponding to page number
                            - schema: {
                                id (integer): the article id which has a bookmark,
                                title (string): the corresponding article's title,
                                content (string): the body of the article,
                                url (string): the source url of the article
                                date (string): date of article publication
                                score (string): a json string containing score information for the breakdown
                                nProvider (string): the name of the news outlet from which the article was sourced from
                            }       
        500:
            - description: unexpected error
    """
    query_text = request.args.get('q', '')
    # country_text = request.args.get('country', '')
    # news_provider_text = request.args.get('nProvider','')
    countries         = request.args.getlist('country[]')   # e.g. ?country=US&country=UK
    news_providers    = request.args.getlist('nProvider[]')
    logger.info(f"Search request query={query_text!r} countries={countries} providers={news_providers}")
    min_score = int(request.args.get('minScore', '0'))
    max_score = int(request.args.get('maxScore', '100'))
    sort = request.args.get('sort', 'newest')
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page 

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
        stmt = stmt.order_by(Article.date.asc())
    elif sort == "highest_score":
        stmt = stmt.order_by(ModelOutput.outputs["score"].as_float().desc())
    elif sort == "lowest_score":
        stmt = stmt.order_by(ModelOutput.outputs["score"].as_float().asc())
    else:
        stmt = stmt.order_by(Article.date.desc())

    # count before applying limit/offset
    total = db.session.execute(select(func.count()).select_from(stmt.subquery())).scalar()

    stmt = stmt.limit(per_page).offset(offset)
    articles = db.session.execute(stmt).all()
    logger.info(f"Search returned {len(articles)} results for query={query_text!r}")
    return jsonify({
        "page":     page,
        "per_page": per_page,
        "total":    total,
        "results": [{
            "id":        a[0].id,
            "title":     a[0].title,
            "content":   a[0].content,
            "url":       a[0].url,
            "date":      a[0].date,
            "score":     a[1].outputs,
            "nProvider": a[2].name,
        } for a in articles]
    }), 200
