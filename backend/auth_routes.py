from flask import Blueprint, jsonify, request
from app.user import login_user, register_user

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    if username is None or password is None:
        return 'Invalid input', 400
    token = login_user(username, password)
    if token is None:
        return 'Invalid credentials', 401
    return jsonify({"token": token}), 200

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    if username is None or password is None:
        return 'Invalid input', 400
    token = register_user(username, password)
    if token is None:
        return 'Registration failed', 400
    return jsonify({"token": token}), 200