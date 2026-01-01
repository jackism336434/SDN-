from flask import Blueprint, request, jsonify
from typing import Dict, List, Any
import sqlite3
from database import get_db_connection, hash_password
from utils.validators import validate_user_data, ValidationError
import re
bp = Blueprint('users', __name__)

@bp.route('/add', methods=['POST'])
def add_user():
    """添加新用户"""
    try:
        data = request.json
        if not data:
            return jsonify({'success': False, 'error': '请求数据为空'}), 400
        
        # 验证输入数据
        errors = validate_user_data(data)
        if errors:
            return jsonify({'success': False, 'errors': errors}), 400
        
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        role = data.get('role', 'guest')
        bandwidth_limit = int(data.get('bandwidth_limit', 10000))
        mac_address = data.get('mac_address', '').strip()
        
        # 检查用户名是否已存在
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
        if cursor.fetchone():
            conn.close()
            return jsonify({'success': False, 'error': '用户名已存在'}), 409
        
        # 创建用户
        password_hash = hash_password(password)
        cursor.execute('''
            INSERT INTO users (username, password_hash, role, bandwidth_limit, mac_address) 
            VALUES (?, ?, ?, ?, ?)
        ''', (username, password_hash, role, bandwidth_limit, mac_address))
        
        user_id = cursor.lastrowid
        conn.commit()
        
        # 获取创建的用户信息
        cursor.execute('''
            SELECT id, username, role, bandwidth_limit, mac_address, created_at 
            FROM users WHERE id = ?
        ''', (user_id,))
        
        user_row = cursor.fetchone()
        conn.close()
        
        user = {
            'id': user_row[0],
            'username': user_row[1],
            'role': user_row[2],
            'bandwidth_limit': user_row[3],
            'mac_address': user_row[4],
            'created_at': user_row[5]
        }
        
        return jsonify({
            'success': True,
            'message': f'用户 {username} 创建成功',
            'data': user
        })
        
    except sqlite3.Error as e:
        if conn:
            conn.rollback()
            conn.close()
        return jsonify({'success': False, 'error': f'数据库错误: {str(e)}'}), 500
    except Exception as e:
        if 'conn' in locals() and conn:
            conn.close()
        return jsonify({'success': False, 'error': f'服务器错误: {str(e)}'}), 500

@bp.route('/', methods=['GET'])
def get_all_users():
    """获取所有用户列表"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 获取查询参数
        role_filter = request.args.get('role')
        search = request.args.get('search', '').strip()
        
        query = '''
            SELECT id, username, role, bandwidth_limit, mac_address, created_at 
            FROM users 
            WHERE 1=1
        '''
        params = []
        
        if role_filter:
            query += ' AND role = ?'
            params.append(role_filter)
        
        if search:
            query += ' AND (username LIKE ? OR mac_address LIKE ?)'
            search_term = f'%{search}%'
            params.extend([search_term, search_term])
        
        query += ' ORDER BY created_at DESC'
        cursor.execute(query, params)
        
        users = []
        for row in cursor.fetchall():
            users.append({
                'id': row[0],
                'username': row[1],
                'role': row[2],
                'bandwidth_limit': row[3],
                'mac_address': row[4],
                'created_at': row[5]
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'data': users,
            'count': len(users)
        })
        
    except Exception as e:
        if 'conn' in locals() and conn:
            conn.close()
        return jsonify({'success': False, 'error': f'获取用户列表失败: {str(e)}'}), 500

@bp.route('/<int:user_id>', methods=['GET'])
def get_user(user_id: int):
    """获取指定用户信息"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, role, bandwidth_limit, mac_address, created_at 
            FROM users WHERE id = ?
        ''', (user_id,))
        
        user_row = cursor.fetchone()
        conn.close()
        
        if not user_row:
            return jsonify({'success': False, 'error': '用户不存在'}), 404
        
        user = {
            'id': user_row[0],
            'username': user_row[1],
            'role': user_row[2],
            'bandwidth_limit': user_row[3],
            'mac_address': user_row[4],
            'created_at': user_row[5]
        }
        
        return jsonify({
            'success': True,
            'data': user
        })
        
    except Exception as e:
        if 'conn' in locals() and conn:
            conn.close()
        return jsonify({'success': False, 'error': f'获取用户信息失败: {str(e)}'}), 500

@bp.route('/<int:user_id>', methods=['PUT'])
def update_user(user_id: int):
    """更新用户信息"""
    try:
        data = request.json
        if not data:
            return jsonify({'success': False, 'error': '请求数据为空'}), 400
        
        # 检查用户是否存在
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM users WHERE id = ?', (user_id,))
        if not cursor.fetchone():
            conn.close()
            return jsonify({'success': False, 'error': '用户不存在'}), 404
        
        # 构建更新语句
        update_fields = []
        params = []
        
        if 'role' in data:
            valid_roles = ['guest', 'staff', 'admin', 'video', 'iot']
            if data['role'] not in valid_roles:
                conn.close()
                return jsonify({'success': False, 'error': f'角色必须是以下之一: {", ".join(valid_roles)}'}), 400
            update_fields.append('role = ?')
            params.append(data['role'])
        
        if 'bandwidth_limit' in data:
            try:
                bandwidth = int(data['bandwidth_limit'])
                if bandwidth <= 0 or bandwidth > 1000000:
                    conn.close()
                    return jsonify({'success': False, 'error': '带宽限制必须在1-1000000kbps之间'}), 400
                update_fields.append('bandwidth_limit = ?')
                params.append(bandwidth)
            except (ValueError, TypeError):
                conn.close()
                return jsonify({'success': False, 'error': '带宽限制必须是数字'}), 400
        
        if 'mac_address' in data:
            mac = data['mac_address'].strip()
            if mac and not re.match(r'^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$', mac):
                conn.close()
                return jsonify({'success': False, 'error': 'MAC地址格式无效'}), 400
            update_fields.append('mac_address = ?')
            params.append(mac)
        
        if not update_fields:
            conn.close()
            return jsonify({'success': False, 'error': '没有要更新的字段'}), 400
        
        # 执行更新
        params.append(user_id)
        update_query = f'UPDATE users SET {", ".join(update_fields)} WHERE id = ?'
        cursor.execute(update_query, params)
        
        # 更新密码（如果有）
        if 'password' in data and data['password']:
            password = data['password'].strip()
            if len(password) < 6:
                conn.close()
                return jsonify({'success': False, 'error': '密码至少6个字符'}), 400
            
            password_hash = hash_password(password)
            cursor.execute('UPDATE users SET password_hash = ? WHERE id = ?', 
                         (password_hash, user_id))
        
        conn.commit()
        
        # 获取更新后的用户信息
        cursor.execute('''
            SELECT id, username, role, bandwidth_limit, mac_address, created_at 
            FROM users WHERE id = ?
        ''', (user_id,))
        
        user_row = cursor.fetchone()
        conn.close()
        
        user = {
            'id': user_row[0],
            'username': user_row[1],
            'role': user_row[2],
            'bandwidth_limit': user_row[3],
            'mac_address': user_row[4],
            'created_at': user_row[5]
        }
        
        return jsonify({
            'success': True,
            'message': '用户信息更新成功',
            'data': user
        })
        
    except sqlite3.Error as e:
        if conn:
            conn.rollback()
            conn.close()
        return jsonify({'success': False, 'error': f'数据库错误: {str(e)}'}), 500
    except Exception as e:
        if 'conn' in locals() and conn:
            conn.close()
        return jsonify({'success': False, 'error': f'服务器错误: {str(e)}'}), 500

@bp.route('/<int:user_id>', methods=['DELETE'])
def delete_user(user_id: int):
    """删除用户"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 检查用户是否存在
        cursor.execute('SELECT username FROM users WHERE id = ?', (user_id,))
        user_row = cursor.fetchone()
        
        if not user_row:
            conn.close()
            return jsonify({'success': False, 'error': '用户不存在'}), 404
        
        username = user_row[0]
        
        # 检查是否是管理员用户
        if username == 'admin':
            conn.close()
            return jsonify({'success': False, 'error': '不能删除admin用户'}), 400
        
        # 删除用户相关的策略记录
        cursor.execute('DELETE FROM policies WHERE username = ?', (username,))
        
        # 删除用户相关的谜题答题记录
        cursor.execute('DELETE FROM puzzle_attempts WHERE username = ?', (username,))
        
        # 删除用户
        cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'用户 {username} 已删除'
        })
        
    except sqlite3.Error as e:
        if conn:
            conn.rollback()
            conn.close()
        return jsonify({'success': False, 'error': f'数据库错误: {str(e)}'}), 500
    except Exception as e:
        if 'conn' in locals() and conn:
            conn.close()
        return jsonify({'success': False, 'error': f'服务器错误: {str(e)}'}), 500

@bp.route('/stats', methods=['GET'])
def get_user_stats():
    """获取用户统计信息"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 总用户数
        cursor.execute('SELECT COUNT(*) FROM users')
        total_users = cursor.fetchone()[0]
        
        # 按角色统计
        cursor.execute('''
            SELECT role, COUNT(*) as count 
            FROM users 
            GROUP BY role 
            ORDER BY count DESC
        ''')
        role_stats = []
        for row in cursor.fetchall():
            role_stats.append({
                'role': row[0],
                'count': row[1]
            })
        
        # 活跃用户（最近7天有登录）
        cursor.execute('''
            SELECT COUNT(DISTINCT username) 
            FROM puzzle_attempts 
            WHERE attempted_at >= datetime('now', '-7 days')
        ''')
        active_users = cursor.fetchone()[0]
        
        # 带宽使用统计
        cursor.execute('''
            SELECT 
                SUM(bandwidth_limit) as total_bandwidth,
                AVG(bandwidth_limit) as avg_bandwidth,
                MIN(bandwidth_limit) as min_bandwidth,
                MAX(bandwidth_limit) as max_bandwidth
            FROM users
        ''')
        bw_row = cursor.fetchone()
        bandwidth_stats = {
            'total': bw_row[0] or 0,
            'average': bw_row[1] or 0,
            'minimum': bw_row[2] or 0,
            'maximum': bw_row[3] or 0
        }
        
        conn.close()
        
        return jsonify({
            'success': True,
            'data': {
                'total_users': total_users,
                'active_users': active_users,
                'role_distribution': role_stats,
                'bandwidth_stats': bandwidth_stats
            }
        })
        
    except Exception as e:
        if 'conn' in locals() and conn:
            conn.close()
        return jsonify({'success': False, 'error': f'获取统计信息失败: {str(e)}'}), 500