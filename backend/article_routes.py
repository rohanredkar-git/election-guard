from flask import Blueprint
from app.db_access import get_article

article_bp = Blueprint('articles', __name__, url_prefix='/articles')

@article_bp.route('/<article_id>', methods=['GET'])
def fetch_article(article_id):
    result = get_article(article_id)
    if result is None:
        return "Article not found", 404
    return result, 200