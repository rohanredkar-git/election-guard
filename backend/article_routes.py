from flask import Blueprint, jsonify, request
from app.db_access import get_article
from app.models import Article, ModelOutput, NewsOutlet
from sqlalchemy import select
from app.db import db

article_bp = Blueprint("articles", __name__, url_prefix="/articles")


@article_bp.route("/<article_id>", methods=["GET"])
def fetch_article(article_id):
    result = get_article(article_id)
    if result is None:
        return "Article not found", 404
    return result, 200


@article_bp.route("", methods=["GET"])
def list_articles():
    """
    GET /articles

    Returns a paginated list of articles with their model output scores.

    Query Parameters:
        page (int): Page number, 1-indexed. Defaults to 1.
        per_page (int): Number of results per page. Defaults to 25, max 25.

    Returns:
        200: JSON object with keys:
            - page (int): Current page number.
            - per_page (int): Number of results per page.
            - results (list): List of articles, each with id, title, content, url, and score.
    """
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 25, type=int), 25)
    offset = (page - 1) * per_page

    stmt = (
        select(Article, ModelOutput, NewsOutlet)
        .join(ModelOutput, Article.id == ModelOutput.article)
        .join(NewsOutlet, Article.news_outlet == NewsOutlet.id)
        .order_by(Article.id.desc())
        .limit(per_page)
        .offset(offset)
    )
    rows = db.session.execute(stmt).all()

    grouped = {}
    for article, output, outlet in rows:
        if article.id not in grouped:
            grouped[article.id] = {"article": article, "outlet": outlet, "outputs": {}}
        grouped[article.id]["outputs"][output.model_slug] = output.outputs

    return (
        jsonify(
            {
                "page": page,
                "per_page": per_page,
                "results": [
                    {
                        "id": g["article"].id,
                        "title": g["article"].title,
                        "content": g["article"].content,
                        "url": g["article"].url,
                        "outlet": g["outlet"].name,
                        "outputs": g["outputs"],
                    }
                    for g in grouped.values()
                ],
            }
        ),
        200,
    )
