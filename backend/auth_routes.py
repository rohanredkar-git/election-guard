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
    result = {"token": login_user(username, password)}
    return jsonify(result), 200

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    if username is None or password is None:
        return 'Invalid input', 400
    result = register_user(username, password)
    print(result)
    return result, 200