from flask import Blueprint, request, jsonify
from app.models import Article,ModelOutput
from sqlalchemy import select
from app.db import db

filters_bp = Blueprint('filter', __name__, url_prefix='/filter')

@filters_bp.route('/countries', methods=['GET'])
def get_countries():
    stmt = select(Article.country).distinct()
    results = db.session.execute(stmt).all()
    return jsonify([r.country for r in results if r.country]), 200

@filters_bp.route('/providers', methods=['GET'])
def get_providers():
    stmt = select(Article.news_provider).distinct()
    results = db.session.execute(stmt).all()
    return jsonify([r.news_provider for r in results if r.news_provider]), 200