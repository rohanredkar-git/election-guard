from flask import Blueprint, request, jsonify
from app.db_access import get_all_articles, search_articles

search_bp = Blueprint('search', __name__, url_prefix='/search')

@search_bp.route('', methods=['GET'])
def fetch_search_results():
    search_query = request.args.get('q')
    result = search_articles(search_query)
    if result is not None:
        return jsonify(result), 200
    return "Something went wrong", 500