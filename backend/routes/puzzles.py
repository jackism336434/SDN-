from flask import Blueprint, request, jsonify
from services.puzzle_service import PuzzleService

bp = Blueprint('puzzles', __name__)
puzzle_service = PuzzleService()

@bp.route('/active', methods=['GET'])
def get_active_puzzles():
    """获取活跃谜题"""
    puzzles = puzzle_service.get_active_puzzles()
    return jsonify({'success': True, 'data': puzzles})

@bp.route('/submit', methods=['POST'])
def submit_answer():
    """提交谜题答案"""
    data = request.json
    
    result = puzzle_service.submit_answer(
        username=data.get('username'),
        puzzle_id=data.get('puzzle_id'),
        answer=data.get('answer')
    )
    
    status_code = 200 if result['success'] else 400
    return jsonify(result), status_code

@bp.route('/history/<username>', methods=['GET'])
def get_puzzle_history(username):
    """获取用户答题历史"""
    history = puzzle_service.get_user_history(username)
    return jsonify({'success': True, 'data': history})