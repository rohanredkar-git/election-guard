import logging
from flask import Blueprint, jsonify, request
from app.user import login_user, register_user
from app.error import UsernameAlreadyTaken, ArticleNotFound, InvalidLoginCredentials

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

<<<<<<< HEAD
=======
logger = logging.getLogger(__name__)
>>>>>>> main

@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Verify a user's credentials and return a token if successful
    ---
    request body:
        - description: json object containing user credentials
        - application/json:
            - schema: {
                username: string,
                password: string
            }
    responses:
        200:
            - description: login successful, returns json object containing authentication token
            - response body:
                - application/json:
                    - schema: {
                        token (string): authentication token which can be used to identify the user
                    }
        400:
            - description: login failed due to invalid input (e.g. malformed request body)
        401:
            - description: login failed due to invalid user credentials
        500:
            - description: unexpected server error

    """
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    if username is None or password is None:
        logger.warning("Login request missing username or password")
        return 'Invalid input', 400
<<<<<<< HEAD
    try:
        token = login_user(username, password)
        if token is None:
            return "Something went wrong", 500
    except InvalidLoginCredentials as error:
        return str(error), 401
=======
    token = login_user(username, password)
    if token is None:
        logger.warning(f"Login failed username={username!r}")
        return 'Invalid credentials', 401
    logger.info(f"Login successful username={username!r}")
>>>>>>> main
    return jsonify({"token": token}), 200

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Create a new user account with unique username and password
    ---
    request body:
        - application/json
            - description: json object containing the new user's credentials
            - schema: {
                username: string,
                password: string
            }
    responses:
        200:
            response body:
                - description: json object containing authentication token to allow immediate account use
                - application/json
                    - schema: {
                        token (string): authentication token which can be used to identify the user
                    }
        400:
            - description: registration failed due to invalid input (e.g. malformed request body)
        409:
            - description: registration failed due to non-unique username
        500:
            - description: unexpected server error

    """
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    if username is None or password is None:
        logger.warning("Register request missing username or password")
        return 'Invalid input', 400
    try:
        token = register_user(username, password)
    except UsernameAlreadyTaken as error:
        return str(error), 409
    if token is None:
        logger.warning(f"Registration failed username={username!r}")
        return 'Registration failed', 400
    logger.info(f"Registration successful username={username!r}")
    return jsonify({"token": token}), 200