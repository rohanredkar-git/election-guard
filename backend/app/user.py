# User service module.
# Handles business logic for user authentication (login, registration),
# JWT token generation, and bookmark management.

import jwt
import bcrypt
from datetime import datetime, timedelta, timezone
from config import Config
from app.db_access import get_user, add_user, check_bookmark, add_bookmark, del_bookmark


def _generate_token(user_id):
    """
    Generates a JWT token for a specific user ID.
    
    Args:
        user_id (int): The ID of the user.
        
    Returns:
        str: The encoded JWT token valid for 7 days.
    """
    payload = {
        "uid": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=7)
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")


def login_user(username, password):
    """
    Authenticates a user by checking their credentials.
    
    Args:
        username (str): The user's username.
        password (str): The user's password.
        
    Returns:
        str: A JWT token if authentication is successful, otherwise None.
    """
    user = get_user(username)
    if user is None:
        return None
    if not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return None
    return _generate_token(user["id"])


def register_user(username, password):
    """
    Registers a new user with a hashed password.
    
    Args:
        username (str): The desired username.
        password (str): The desired password.
        
    Returns:
        str: A JWT token for the new user if successful, otherwise None.
    """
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
    
    Args:
        user_id (int): The user's ID.
        article_id (int): The article's ID.
        turnon (bool): Whether to add (True) or remove (False) the bookmark.
    """
    already_bookmarked = check_bookmark(user_id, article_id)

    if turnon and not already_bookmarked:
        add_bookmark(user_id, article_id)
    elif not turnon and already_bookmarked:
        del_bookmark(user_id, article_id)
