import bcrypt
import jwt

from app.db_access import get_user, add_user, add_bookmark, del_bookmark
from config import Config

def login_user(username, password):
    db_result = get_user(username)
    if db_result is not None and bcrypt.checkpw(password.encode(), db_result["password_hash"].encode()):
        payload = {"uid": db_result["id"]}
        token = jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")
        return token
    return None

def register_user(username, password):
    hashed_password = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    db_result = add_user(username, hashed_password)
    payload = {"uid": db_result["id"]}
    token = jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")
    return token

def toggle_bookmark(user_id, article_id, turnon):
    result = None
    if turnon == "true":
        result = add_bookmark(user_id, article_id)
    elif turnon == "false":
        result = del_bookmark(user_id, article_id)