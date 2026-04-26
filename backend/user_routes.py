import jwt
import logging

from flask import Blueprint, jsonify, request

from app.db_access import get_bookmarks
from config import Config

logger = logging.getLogger(__name__)

user_bp = Blueprint('user', __name__, url_prefix='/user')

@user_bp.route('bookmarks', methods=['GET'])
def get_user_bookmarks():
    """
    Retrieves the bookmarked articles for the authenticated user.

    Requires a valid JWT Bearer token in the 'Authorization' header.

    Returns:
        Response: JSON list of bookmarked articles if successful (200),
                 otherwise an error message (401).
    """
    authorisation_header = request.headers.get("Authorization")
    if authorisation_header is None:
        logger.warning("Get bookmarks request missing auth token")
        return "Missing authorisation token", 401
    authorisation = authorisation_header.split(" ")
    if len(authorisation) != 2 or authorisation[0] != "Bearer":
        logger.warning("Get bookmarks request malformed auth header")
        return "Invalid authorisation token", 401
    data = None
    try:
        data = jwt.decode(authorisation[1], Config.JWT_SECRET_KEY, algorithms="HS256")
    except:
        logger.warning("Get bookmarks request invalid JWT")
        return "Invalid authorisation token", 401
    logger.info(f"Fetching bookmarks uid={data['uid']}")
    bookmarks = get_bookmarks(data["uid"])
    logger.info(f"Returning {len(bookmarks)} bookmarks uid={data['uid']}")
    return jsonify(bookmarks), 200