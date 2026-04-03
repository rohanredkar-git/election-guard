from flask import Blueprint

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/login', methods=['POST'])
def login():
    return 'OK', 200

@auth_bp.route('/register', methods=['POST'])
def register():
    return 'OK', 200