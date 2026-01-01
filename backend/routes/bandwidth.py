from flask import Blueprint, request, jsonify
from services.bandwidth_service import BandwidthService

bp = Blueprint('bandwidth', __name__)
bandwidth_service = BandwidthService()

@bp.route('/manual', methods=['POST'])
def set_bandwidth():
    """设置带宽"""
    data = request.json
    
    result = bandwidth_service.set_manual_bandwidth(
        username=data.get('username'),
        port_no=data.get('port_no'),
        bandwidth_kbps=data.get('bandwidth_kbps')
    )
    
    if result['success']:
        return jsonify({'success': True, 'message': result['message']})
    else:
        return jsonify({'success': False, 'error': result['error']}), 400

@bp.route('/clear', methods=['POST'])
def clear_bandwidth():
    """清除带宽限制"""
    data = request.json
    
    result = bandwidth_service.clear_bandwidth(
        username=data.get('username'),
        port_no=data.get('port_no')
    )
    
    if result['success']:
        return jsonify({'success': True, 'message': result['message']})
    else:
        return jsonify({'success': False, 'error': result['error']}), 400

@bp.route('/policies', methods=['GET'])
def get_bandwidth_policies():
    """获取所有带宽策略"""
    policies = bandwidth_service.get_all_policies()
    return jsonify({'success': True, 'data': policies})