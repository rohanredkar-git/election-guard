import logging
from flask import Blueprint, jsonify, request
from app.user import login_user, register_user

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

logger = logging.getLogger(__name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    if username is None or password is None:
        logger.warning("Login request missing username or password")
        return 'Invalid input', 400
    token = login_user(username, password)
    if token is None:
        logger.warning(f"Login failed username={username!r}")
        return 'Invalid credentials', 401
    logger.info(f"Login successful username={username!r}")
    return jsonify({"token": token}), 200

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    if username is None or password is None:
        logger.warning("Register request missing username or password")
        return 'Invalid input', 400
    token = register_user(username, password)
    if token is None:
        logger.warning(f"Registration failed username={username!r}")
        return 'Registration failed', 400
    logger.info(f"Registration successful username={username!r}")
    return jsonify({"token": token}), 200