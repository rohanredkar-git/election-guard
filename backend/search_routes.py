from flask import Blueprint, request

search_bp = Blueprint('search', __name__, url_prefix='/search')

@search_bp.route('', methods=['GET'])
def fetch_search_results():
    query = request.args.get('q')
    print(query)

    return query, 200