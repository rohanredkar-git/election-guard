import jwt
import logging

from flask import Blueprint, jsonify, request
from sqlalchemy import select, func
from app.db_access import get_article
from app.models import Article, ModelOutput, NewsOutlet
from app.db import db
from app.user import toggle_bookmark
from config import Config

logger = logging.getLogger(__name__)


@article_bp.route("/<int:article_id>", methods=["GET"])
def fetch_article(article_id):
    """
    Retrieve an article along with its analysis
    ---
    path parameters:
        article_id (integer):
            - description: article id of article to retrieve
    responses:
        200:
            - description: article retrieval successful, returns json object containing data
            - response body:
                - application/json:
                    - schema: {
                        id (integer): the article's id,
                        title (string): the article's title,
                        content (string): the body of the article,
                        url (string): the url from which the article was sourced from,
                        score (string): a json string containing score information for the breakdown,
                        nProvider (string): the news outlet from which the article was sourced from
                    }
        404:
            - description: retrieval failed because article does not exist
        500:
            - description: unexpected server error

    """
    logger.info(f"Fetching article id={article_id}")
    result = get_article(article_id)
    if result is None:
        logger.warning(f"Article not found id={article_id}")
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

    total = db.session.execute(select(func.count()).select_from(Article)).scalar()

    stmt = (
        select(Article, ModelOutput, NewsOutlet)
        .join(ModelOutput, Article.id == ModelOutput.article)
        .join(NewsOutlet, Article.news_outlet == NewsOutlet.id)
        .order_by(Article.id.desc())
        .limit(per_page)
        .offset(offset)
    )
    rows = db.session.execute(stmt).all()
    logger.info(f"Listing articles page={page} per_page={per_page} count={len(rows)}")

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
                        "date": g["article"].date.isoformat() if g["article"].date else None,
                        "nProvider": g["outlet"].name,
                        "score": list(g["outputs"].values())[0], # matches article.score.score
                    }
                    for g in grouped.values()
                ],
            }
        ),
        200,
    )

@article_bp.route("/<int:article_id>/bookmark", methods=["PUT"])
def set_bookmark(article_id):
    """
    Set or unset an article bookmark for a user
    ---
    headers:
        - Authorization (string):
            - description: string containing bearer authentication token
            - format: "Bearer {token}"
    path parameters:
        article_id (integer):
            - description: article id of bookmark to toggle
    query parameters:
        - on (boolean):
            - description: whether the bookmark is to be turned on or off
            - format: case insensitive string corresponding to "true" or "false"
    responses:
        200:
            - description: bookmark success (this occurs even if bookmark is effectively unchanged)
            or bookmark doesn't exist during deletion
        400:
            - description: bookmark failed due to invalid input (e.g. incorrect query parameters)
        401:
            - description: bookmark failed due to invalid user authentication token
        404:
            - description: bookmark adding failed because article does not exist
        500:
            - description: unexpected server error

    """
    turnon = request.args.get("on")
    if turnon is None:
        return "Invalid input", 400
    turnon = turnon.lower() == "true"
    authorisation_header = request.headers.get("Authorization")
    if authorisation_header is None:
        logger.warning(f"Bookmark request missing auth token article_id={article_id}")
        return "Missing authorisation token", 401
    authorisation = authorisation_header.split(" ")
    if len(authorisation) != 2 or authorisation[0] != "Bearer":
        logger.warning(f"Bookmark request malformed auth header article_id={article_id}")
        return "Invalid authorisation token", 401
    data = None
    try:
        data = jwt.decode(authorisation[1], Config.JWT_SECRET_KEY, algorithms="HS256")
    except:
        logger.warning(f"Bookmark request invalid JWT article_id={article_id}")
        return "Invalid authorisation token", 401
    try:
        toggle_bookmark(data["uid"], article_id, turnon)
        logger.info(f"Bookmark toggled uid={data['uid']} article_id={article_id} on={turnon}")
    except ArticleNotFound as error:
        return str(error), 404
    return "OK", 200
