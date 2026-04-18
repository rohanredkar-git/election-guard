import jwt

from flask import Blueprint, jsonify, request

from app.db_access import get_bookmarks
from config import Config


user_bp = Blueprint('user', __name__, url_prefix='/user')

@user_bp.route('bookmarks', methods=['GET'])
def get_user_bookmarks():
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