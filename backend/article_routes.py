from flask import Blueprint

article_bp = Blueprint('articles', __name__, url_prefix='/articles')

@article_bp.route('/<article_id>', methods=['GET'])
def fetch_article(article_id):
    return article_id, 200