from flask import Blueprint, jsonify, request
from app.db_access import get_article
from app.models import Article, ModelOutput, NewsOutlet
from sqlalchemy import select
from app.db import db

outlets_bp = Blueprint("outlets", __name__, url_prefix="/outlets")


@outlets_bp.route("", methods=["GET"])
def list_outlets():
    outlets = NewsOutlet.query.all()
    return (
        jsonify([{"id": o.id, "name": o.name, "country": o.country} for o in outlets]),
        200,
    )
