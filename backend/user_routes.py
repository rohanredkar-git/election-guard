from flask import Blueprint

user_bp = Blueprint('user', __name__, url_prefix='/user')

@user_bp.route('bookmarks', methods=['GET'])
def get_user_bookmarks():
    return 'OK', 200