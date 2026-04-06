import jwt
import bcrypt
from datetime import datetime, timedelta, timezone
from config import Config
from app.db_access import get_user, add_user, check_bookmark, add_bookmark, del_bookmark


def _generate_token(user_id):
    payload = {
        "uid": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=7)
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")


def login_user(username, password):
    user = get_user(username)
    if user is None:
        return None
    if not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return None
    return _generate_token(user["id"])


def register_user(username, password):
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user = add_user(username, password_hash)
    if user is None:
        return None
    return _generate_token(user["id"])


def toggle_bookmark(user_id, article_id, turnon):
    """
    Add or remove a bookmark based on `turnon`.
    If turnon is True, adds the bookmark (if not already present).
    If turnon is False, removes the bookmark (if present).
    """
    already_bookmarked = check_bookmark(user_id, article_id)

    if turnon and not already_bookmarked:
        add_bookmark(user_id, article_id)
    elif not turnon and already_bookmarked:
        del_bookmark(user_id, article_id)
