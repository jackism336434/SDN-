from flask import Blueprint, request, jsonify, current_app
from services.odl_service import ODLService
from database import get_db_connection
import time
import sys
import platform
import subprocess

bp = Blueprint('system', __name__)
odl_service = ODLService()

@bp.route('/test/odl', methods=['GET'])
def test_odl_connection():
    """测试ODL控制器连接"""
    try:
        connected, message = odl_service.test_connection()
        
        if connected:
            return jsonify({
                'success': True,
                'connected': True,
                'message': 'ODL控制器连接成功',
                'data': {
                    'url': odl_service.base_url,
                    'version': odl_service.get_odl_version(),
                    'status': 'active'
                }
            })
        else:
            return jsonify({
                'success': False,
                'connected': False,
                'message': message or 'ODL控制器连接失败',
                'data': {
                    'url': odl_service.base_url,
                    'status': 'inactive'
                }
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'connected': False,
            'message': f'连接测试异常: {str(e)}',
            'data': {
                'url': odl_service.base_url,
                'status': 'error'
            }
        })

@bp.route('/switches', methods=['GET'])
def get_odl_switches():
    """获取ODL控制器中的交换机列表"""
    try:
        switches = odl_service.get_switches()
        
        if switches:
            return jsonify({
                'success': True,
                'data': switches,
                'count': len(switches)
            })
        else:
            return jsonify({
                'success': False,
                'message': '未找到交换机',
                'data': []
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取交换机列表失败: {str(e)}',
            'data': []
        })

@bp.route('/install/default', methods=['POST'])
def install_default_flows():
    """安装默认流表规则"""
    try:
        data = request.json or {}
        switch_id = data.get('switch_id')
        
        if not switch_id:
            # 如果没有指定交换机，使用第一个
            switches = odl_service.get_switches()
            if not switches:
                return jsonify({
                    'success': False,
                    'message': '未找到可用的交换机'
                }), 400
            switch_id = switches[0]['id']
        
        success, message = odl_service.install_default_flows(switch_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'默认流表安装成功: {message}',
                'data': {
                    'switch_id': switch_id,
                    'action': 'installed'
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': f'默认流表安装失败: {message}'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'流表安装异常: {str(e)}'
        }), 500

@bp.route('/flows/<string:switch_id>', methods=['GET'])
def get_switch_flows(switch_id: str):
    """获取指定交换机的流表规则"""
    try:
        flows = odl_service.get_flows(switch_id)
        
        if flows is not None:
            return jsonify({
                'success': True,
                'data': {
                    'switch_id': switch_id,
                    'flows': flows,
                    'count': len(flows) if flows else 0
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': f'无法获取交换机 {switch_id} 的流表',
                'data': {
                    'switch_id': switch_id,
                    'flows': []
                }
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取流表失败: {str(e)}',
            'data': {
                'switch_id': switch_id,
                'flows': []
            }
        }), 500

@bp.route('/topology', methods=['GET'])
def get_network_topology():
    """获取网络拓扑信息"""
    try:
        topology = odl_service.get_topology()
        
        if topology:
            return jsonify({
                'success': True,
                'data': topology
            })
        else:
            return jsonify({
                'success': False,
                'message': '无法获取网络拓扑信息',
                'data': None
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取网络拓扑失败: {str(e)}',
            'data': None
        }), 500

@bp.route('/stats/network', methods=['GET'])
def get_network_stats():
    """获取网络统计信息"""
    try:
        stats = odl_service.get_network_stats()
        
        if stats:
            return jsonify({
                'success': True,
                'data': stats
            })
        else:
            return jsonify({
                'success': False,
                'message': '无法获取网络统计信息',
                'data': {}
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取网络统计失败: {str(e)}',
            'data': {}
        }), 500

@bp.route('/status', methods=['GET'])
def get_system_status():
    """获取系统状态信息"""
    try:
        # 数据库连接状态
        db_status = 'unknown'
        try:
            conn = get_db_connection()
            conn.execute('SELECT 1')
            db_status = 'connected'
            conn.close()
        except Exception as e:
            db_status = f'error: {str(e)}'
        
        # ODL连接状态
        odl_connected, odl_message = odl_service.test_connection()
        
        # 获取交换机数量
        switches = odl_service.get_switches() or []
        
        # 系统信息
        system_info = {
            'platform': platform.platform(),
            'python_version': sys.version,
            'timestamp': time.time(),
            'odl_base_url': odl_service.base_url
        }
        
        # 数据库统计
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM users')
        user_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM policies')
        policy_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM puzzles')
        puzzle_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM puzzle_attempts')
        attempt_count = cursor.fetchone()[0]
        
        conn.close()
        
        return jsonify({
            'success': True,
            'data': {
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'database': {
                    'status': db_status,
                    'user_count': user_count,
                    'policy_count': policy_count,
                    'puzzle_count': puzzle_count,
                    'attempt_count': attempt_count
                },
                'odl_controller': {
                    'connected': odl_connected,
                    'message': odl_message,
                    'switch_count': len(switches),
                    'switches': switches[:5]  # 只返回前5个
                },
                'system': system_info
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取系统状态失败: {str(e)}',
            'data': {}
        }), 500

@bp.route('/ping', methods=['GET'])
def ping():
    """系统健康检查"""
    return jsonify({
        'success': True,
        'message': 'SDN带宽管理系统运行正常',
        'timestamp': time.time(),
        'version': '1.0.0'
    })

@bp.route('/config', methods=['GET'])
def get_system_config():
    """获取系统配置信息（不包含敏感信息）"""
    config = {}
    
    # 从app配置中获取非敏感配置
    for key, value in current_app.config.items():
        if not key.startswith('SECRET_') and not key.startswith('PASSWORD_'):
            config[key] = value
    
    return jsonify({
        'success': True,
        'data': config
    })

@bp.route('/logs/<string:log_type>', methods=['GET'])
def get_system_logs(log_type: str):
    """获取系统日志"""
    try:
        # 只允许获取特定类型的日志
        allowed_types = ['system', 'access', 'error', 'odl']
        if log_type not in allowed_types:
            return jsonify({
                'success': False,
                'error': f'日志类型必须是: {", ".join(allowed_types)}'
            }), 400
        
        # 这里可以连接到实际的日志系统
        # 简化示例：返回模拟的日志
        logs = [
            f'{log_type.upper()} 2024-01-15 10:00:00 - 系统启动',
            f'{log_type.upper()} 2024-01-15 10:05:00 - 用户admin登录',
            f'{log_type.upper()} 2024-01-15 10:10:00 - 带宽策略已更新',
            f'{log_type.upper()} 2024-01-15 10:15:00 - ODL控制器连接正常',
            f'{log_type.upper()} 2024-01-15 10:20:00 - 谜题答案已提交'
        ]
        
        return jsonify({
            'success': True,
            'data': {
                'log_type': log_type,
                'logs': logs,
                'count': len(logs)
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取日志失败: {str(e)}'
        }), 500