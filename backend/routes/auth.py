from flask import Blueprint, request, jsonify
from services.user_service import UserService
from utils.validators import validate_login_data

bp = Blueprint('auth', __name__)
user_service = UserService()

@bp.route('/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.json
    errors = validate_login_data(data)
    
    if errors:
        return jsonify({'success': False, 'errors': errors}), 400
    
    username = data.get('username')
    password = data.get('password')
    
    result = user_service.authenticate(username, password)
    
    if result['success']:
        return jsonify({
            'success': True,
            'data': {
                'user': result['user']
            }
        })
    else:
        return jsonify({
            'success': False,
            'error': result['error']
        }), 401