from flask import Blueprint, jsonify
from app.models import Article, ModelOutput, NewsOutlet
from sqlalchemy import select, func
from app.db import db

outlets_bp = Blueprint("outlets", __name__, url_prefix="/outlets")


@outlets_bp.route("", methods=["GET"])
def list_outlets():
    """
    Retrieves a list of all news outlets.

    Returns:
        Response: JSON list of outlets with their id, name, and country.
    """
    outlets = NewsOutlet.query.all()
    return jsonify([
        {"id": o.id, "name": o.name, "country": o.country}
        for o in outlets
    ]), 200


@outlets_bp.route("/stats", methods=["GET"])
def outlet_stats():
    """
    Retrieves statistical data for each news outlet.

    Calculates the total number of articles and the average bias score
    per outlet, sorted by the highest average score first.

    Returns:
        Response: JSON list of outlets with article counts and average scores.
    """
    stmt = (
        select(
            NewsOutlet.id,
            NewsOutlet.name,
            NewsOutlet.country,
            func.count(Article.id).label("article_count"),
            func.avg(ModelOutput.outputs["score"].as_float()).label("avg_score"),
        )
        .join(Article, Article.news_outlet == NewsOutlet.id)
        .join(ModelOutput, ModelOutput.article == Article.id)
        .group_by(NewsOutlet.id, NewsOutlet.name, NewsOutlet.country)
        .order_by(func.avg(ModelOutput.outputs["score"].as_float()).desc())
    )

    rows = db.session.execute(stmt).all()

    return jsonify([
        {
            "id":            row.id,
            "name":          row.name,
            "country":       row.country,
            "article_count": row.article_count,
            "avg_score":     round(row.avg_score, 2),
        }
        for row in rows
    ]), 200