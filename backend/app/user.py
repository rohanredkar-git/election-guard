import jwt
import bcrypt
from datetime import datetime, timedelta, timezone
from config import Config
from app.db_access import get_user, add_user, check_bookmark, add_bookmark, del_bookmark
from app.error import ArticleNotFound, UsernameAlreadyTaken, InvalidLoginCredentials


def _generate_token(user_id):
    """
    Helper function to generate jwt tokens
    parameters:
        - user_id (integer): a unique identifier for a user
    returns:
        - JWT token (string): authentication token containing user id and time to expiry
    """
    payload = {
        "uid": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=7)
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")


def login_user(username, password):
    """
    Get user matching username and check password against the stored password hash
    to determine login success by returning generated jwt token
    ---
    parameters:
        - username (string): a unique identifier for a user
        - password (string): authentication password for username
    exceptions:
        - InvalidLoginCredentials: username is not found or password incorrect
        (obfuscated for security reasons)
    returns:
        - JWT token (string): authentication token containing user id and time to expiry
    """
    user = None
    try:
        user = get_user(username)
    except InvalidLoginCredentials:
        raise
    if user is None:
        return None
    if not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return None
    return _generate_token(user["id"])


def register_user(username, password):
    """
    Attempt to add a new user account to the database
    ---
    parameters:
        - username (string): a unique identifier for a user
        - password (string): authentication password for username
    exceptions:
        - UsernameAlreadyTaken: username is already used
    returns:
        - string: JWT authentication token containing user id and time to expiry
    """
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user = None
    try:
        user = add_user(username, password_hash)
    except UsernameAlreadyTaken:
        raise
    if user is None:
        return None
    return _generate_token(user["id"])


def toggle_bookmark(user_id, article_id, turnon):
    """
    Add or remove a bookmark to an article for a user based on `turnon`.
    ---
    Parameters:
        - turnon (boolean): whether to add or remove the bookmark
    Exceptions:
        - ArticleNotFound: the article attempted to be bookmarked doesn't not exist
    """
    already_bookmarked = check_bookmark(user_id, article_id)
    if turnon and not already_bookmarked:
        try:
            add_bookmark(user_id, article_id)
        except ArticleNotFound:
            raise
    elif not turnon and already_bookmarked:
        del_bookmark(user_id, article_id)
