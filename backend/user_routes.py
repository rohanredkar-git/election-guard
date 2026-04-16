import jwt

from flask import Blueprint, jsonify, request

from app.db_access import get_bookmarks
from config import Config


user_bp = Blueprint('user', __name__, url_prefix='/user')

@user_bp.route('bookmarks', methods=['GET'])
def get_user_bookmarks():
    """
    Get a list of a user's bookmarked articles
    ---
    headers:
        - Authorization (string):
            - description: string containing bearer authentication token
            - format: "Bearer {token}"
    responses:
        200:
            - description: retrieval successful, returns json object containing a list of article details
            - response body:
                - application/json:
                    - list
                        - items:
                            - schema: {
                                id (integer): the article id which has a bookmark,
                                title (string): the corresponding article's title,
                                content (string): the body of the article,
                                news_outlet (string): the name of the news outlet from which the article was sourced from,
                                score (string): a json string containing score information for the breakdown
                            }
        400:
            - description: login failed due to invalid input (e.g. malformed request body)
        401:
            - description: login failed due to invalid user credentials
        500:
            - description: unexpected server error

    """
    authorisation_header = request.headers.get("Authorization")
    if authorisation_header is None:
        return "Missing authorisation token", 401
    authorisation = authorisation_header.split(" ")
    if len(authorisation) != 2 or authorisation[0] != "Bearer":
        return "Invalid authorisation token", 401
    data = None
    try:
        data = jwt.decode(authorisation[1], Config.JWT_SECRET_KEY, algorithms="HS256")
    except:
        return "Invalid authorisation token", 401
    return jsonify(get_bookmarks(data["uid"])), 200