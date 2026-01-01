from typing import Dict, List, Optional, Tuple, Any
import re
import sqlite3
from datetime import datetime, timedelta
from database import get_db_connection, hash_password
from models.models import User, UserRole
from utils.validators import validate_username, validate_password, validate_mac_address
from services.odl_service import ODLService

class UserService:
    """用户服务类"""
    
    def __init__(self):
        self.odl_service = ODLService()
    
    def authenticate(self, username: str, password: str) -> Dict[str, Any]:
        """用户认证"""
        try:
            if not username or not password:
                return {
                    'success': False,
                    'error': '用户名和密码不能为空'
                }
            
            # 验证用户名格式
            username_errors = validate_username(username)
            if username_errors:
                return {
                    'success': False,
                    'error': '; '.join(username_errors)
                }
            
            # 验证密码格式
            password_errors = validate_password(password)
            if password_errors:
                return {
                    'success': False,
                    'error': '; '.join(password_errors)
                }
            
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 查询用户
            cursor.execute('''
                SELECT id, username, password_hash, role, bandwidth_limit, mac_address, created_at
                FROM users WHERE username = ?
            ''', (username,))
            
            user_row = cursor.fetchone()
            conn.close()
            
            if not user_row:
                return {
                    'success': False,
                    'error': '用户名或密码错误'
                }
            
            # 验证密码
            user_id, username, stored_hash, role, bandwidth_limit, mac_address, created_at = user_row
            
            if stored_hash != hash_password(password):
                return {
                    'success': False,
                    'error': '用户名或密码错误'
                }
            
            # 创建用户对象
            user = User(
                id=user_id,
                username=username,
                password_hash=stored_hash,
                role=role,
                bandwidth_limit=bandwidth_limit,
                mac_address=mac_address,
                created_at=datetime.fromisoformat(created_at) if created_at else None
            )
            
            # 记录登录日志
            self._log_login(username, True)
            
            return {
                'success': True,
                'user': user.to_dict()
            }
            
        except Exception as e:
            # 记录登录失败日志
            self._log_login(username, False, str(e))
            return {
                'success': False,
                'error': f'认证失败: {str(e)}'
            }
    
    def create_user(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建新用户"""
        try:
            # 验证必填字段
            required_fields = ['username', 'password']
            for field in required_fields:
                if not user_data.get(field):
                    return {
                        'success': False,
                        'error': f'{field}不能为空'
                    }
            
            username = user_data['username'].strip()
            password = user_data['password'].strip()
            role = user_data.get('role', UserRole.GUEST.value)
            bandwidth_limit = int(user_data.get('bandwidth_limit', 10000))
            mac_address = user_data.get('mac_address', '').strip()
            
            # 验证用户名
            username_errors = validate_username(username)
            if username_errors:
                return {
                    'success': False,
                    'error': '; '.join(username_errors)
                }
            
            # 验证密码
            password_errors = validate_password(password)
            if password_errors:
                return {
                    'success': False,
                    'error': '; '.join(password_errors)
                }
            
            # 验证角色
            valid_roles = [role.value for role in UserRole]
            if role not in valid_roles:
                return {
                    'success': False,
                    'error': f'角色必须是以下之一: {", ".join(valid_roles)}'
                }
            
            # 验证带宽限制
            if not 0 < bandwidth_limit <= 1000000:  # 最大1Gbps
                return {
                    'success': False,
                    'error': '带宽限制必须在1-1000000kbps之间'
                }
            
            # 验证MAC地址
            if mac_address and not validate_mac_address(mac_address):
                return {
                    'success': False,
                    'error': 'MAC地址格式无效'
                }
            
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 检查用户名是否已存在
            cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
            if cursor.fetchone():
                conn.close()
                return {
                    'success': False,
                    'error': '用户名已存在'
                }
            
            # 检查MAC地址是否已使用
            if mac_address:
                cursor.execute('SELECT username FROM users WHERE mac_address = ?', (mac_address,))
                existing_user = cursor.fetchone()
                if existing_user:
                    conn.close()
                    return {
                        'success': False,
                        'error': f'MAC地址已被用户 {existing_user[0]} 使用'
                    }
            
            # 创建用户
            password_hash = hash_password(password)
            cursor.execute('''
                INSERT INTO users (username, password_hash, role, bandwidth_limit, mac_address)
                VALUES (?, ?, ?, ?, ?)
            ''', (username, password_hash, role, bandwidth_limit, mac_address))
            
            user_id = cursor.lastrowid
            
            # 获取创建的用户
            cursor.execute('''
                SELECT id, username, role, bandwidth_limit, mac_address, created_at
                FROM users WHERE id = ?
            ''', (user_id,))
            
            user_row = cursor.fetchone()
            conn.commit()
            conn.close()
            
            user = User(
                id=user_row[0],
                username=user_row[1],
                password_hash=password_hash,
                role=user_row[2],
                bandwidth_limit=user_row[3],
                mac_address=user_row[4],
                created_at=datetime.fromisoformat(user_row[5]) if user_row[5] else None
            )
            
            # 记录用户创建日志
            self._log_user_action('create', username, True)
            
            return {
                'success': True,
                'message': f'用户 {username} 创建成功',
                'data': user.to_dict()
            }
            
        except sqlite3.IntegrityError as e:
            if 'conn' in locals() and conn:
                conn.rollback()
                conn.close()
            return {
                'success': False,
                'error': f'数据库完整性错误: {str(e)}'
            }
        except Exception as e:
            if 'conn' in locals() and conn:
                conn.close()
            # 记录失败日志
            self._log_user_action('create', user_data.get('username', ''), False, str(e))
            return {
                'success': False,
                'error': f'创建用户失败: {str(e)}'
            }
    
    def get_user(self, user_id: int) -> Dict[str, Any]:
        """获取单个用户信息"""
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
                return {
                    'success': False,
                    'error': '用户不存在'
                }
            
            user = User(
                id=user_row[0],
                username=user_row[1],
                password_hash='',  # 不返回密码哈希
                role=user_row[2],
                bandwidth_limit=user_row[3],
                mac_address=user_row[4],
                created_at=datetime.fromisoformat(user_row[5]) if user_row[5] else None
            )
            
            return {
                'success': True,
                'data': user.to_dict()
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'获取用户信息失败: {str(e)}'
            }
    
    def get_user_by_username(self, username: str) -> Dict[str, Any]:
        """根据用户名获取用户信息"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, username, role, bandwidth_limit, mac_address, created_at
                FROM users WHERE username = ?
            ''', (username,))
            
            user_row = cursor.fetchone()
            conn.close()
            
            if not user_row:
                return {
                    'success': False,
                    'error': '用户不存在'
                }
            
            user = User(
                id=user_row[0],
                username=user_row[1],
                password_hash='',  # 不返回密码哈希
                role=user_row[2],
                bandwidth_limit=user_row[3],
                mac_address=user_row[4],
                created_at=datetime.fromisoformat(user_row[5]) if user_row[5] else None
            )
            
            return {
                'success': True,
                'data': user.to_dict()
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'获取用户信息失败: {str(e)}'
            }
    
    def get_all_users(self, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """获取所有用户"""
        try:
            filters = filters or {}
            
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 构建查询
            query = '''
                SELECT id, username, role, bandwidth_limit, mac_address, created_at
                FROM users WHERE 1=1
            '''
            params = []
            
            # 应用过滤器
            if filters.get('role'):
                query += ' AND role = ?'
                params.append(filters['role'])
            
            if filters.get('search'):
                search_term = f"%{filters['search']}%"
                query += ' AND (username LIKE ? OR mac_address LIKE ?)'
                params.extend([search_term, search_term])
            
            if filters.get('min_bandwidth'):
                query += ' AND bandwidth_limit >= ?'
                params.append(filters['min_bandwidth'])
            
            if filters.get('max_bandwidth'):
                query += ' AND bandwidth_limit <= ?'
                params.append(filters['max_bandwidth'])
            
            # 排序
            sort_field = filters.get('sort', 'created_at')
            sort_order = 'DESC' if filters.get('order', 'desc').lower() == 'desc' else 'ASC'
            query += f' ORDER BY {sort_field} {sort_order}'
            
            # 分页
            limit = filters.get('limit')
            offset = filters.get('offset')
            if limit is not None:
                query += ' LIMIT ?'
                params.append(limit)
                if offset is not None:
                    query += ' OFFSET ?'
                    params.append(offset)
            
            cursor.execute(query, params)
            
            users = []
            for row in cursor.fetchall():
                user = User(
                    id=row[0],
                    username=row[1],
                    password_hash='',  # 不返回密码哈希
                    role=row[2],
                    bandwidth_limit=row[3],
                    mac_address=row[4],
                    created_at=datetime.fromisoformat(row[5]) if row[5] else None
                )
                users.append(user.to_dict())
            
            # 获取总数
            count_query = 'SELECT COUNT(*) FROM users WHERE 1=1'
            count_params = []
            
            for i, param in enumerate(params):
                if 'LIMIT' in query and i >= len(params) - (2 if offset is not None else 1):
                    break
                count_params.append(param)
            
            cursor.execute(count_query, count_params)
            total = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'success': True,
                'data': {
                    'users': users,
                    'total': total,
                    'page': (offset // limit) + 1 if limit and offset else 1,
                    'page_size': limit
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'获取用户列表失败: {str(e)}'
            }
    
    def update_user(self, user_id: int, update_data: Dict[str, Any]) -> Dict[str, Any]:
        """更新用户信息"""
        try:
            if not update_data:
                return {
                    'success': False,
                    'error': '没有要更新的数据'
                }
            
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 检查用户是否存在
            cursor.execute('SELECT username FROM users WHERE id = ?', (user_id,))
            user_row = cursor.fetchone()
            
            if not user_row:
                conn.close()
                return {
                    'success': False,
                    'error': '用户不存在'
                }
            
            username = user_row[0]
            
            # 构建更新语句
            update_fields = []
            params = []
            
            # 处理可更新字段
            if 'role' in update_data:
                role = update_data['role']
                valid_roles = [role.value for role in UserRole]
                if role not in valid_roles:
                    conn.close()
                    return {
                        'success': False,
                        'error': f'角色必须是以下之一: {", ".join(valid_roles)}'
                    }
                update_fields.append('role = ?')
                params.append(role)
            
            if 'bandwidth_limit' in update_data:
                bandwidth = int(update_data['bandwidth_limit'])
                if not 0 < bandwidth <= 1000000:
                    conn.close()
                    return {
                        'success': False,
                        'error': '带宽限制必须在1-1000000kbps之间'
                    }
                update_fields.append('bandwidth_limit = ?')
                params.append(bandwidth)
            
            if 'mac_address' in update_data:
                mac_address = update_data['mac_address'].strip()
                if mac_address and not validate_mac_address(mac_address):
                    conn.close()
                    return {
                        'success': False,
                        'error': 'MAC地址格式无效'
                    }
                # 检查MAC地址是否被其他用户使用
                if mac_address:
                    cursor.execute('SELECT username FROM users WHERE mac_address = ? AND id != ?', 
                                 (mac_address, user_id))
                    existing_user = cursor.fetchone()
                    if existing_user:
                        conn.close()
                        return {
                            'success': False,
                            'error': f'MAC地址已被用户 {existing_user[0]} 使用'
                        }
                update_fields.append('mac_address = ?')
                params.append(mac_address)
            
            # 更新密码
            if 'password' in update_data and update_data['password']:
                password = update_data['password'].strip()
                password_errors = validate_password(password)
                if password_errors:
                    conn.close()
                    return {
                        'success': False,
                        'error': '; '.join(password_errors)
                    }
                
                password_hash = hash_password(password)
                update_fields.append('password_hash = ?')
                params.append(password_hash)
            
            if not update_fields:
                conn.close()
                return {
                    'success': False,
                    'error': '没有有效的更新字段'
                }
            
            # 执行更新
            params.append(user_id)
            update_query = f'UPDATE users SET {", ".join(update_fields)} WHERE id = ?'
            cursor.execute(update_query, params)
            
            # 获取更新后的用户信息
            cursor.execute('''
                SELECT id, username, role, bandwidth_limit, mac_address, created_at
                FROM users WHERE id = ?
            ''', (user_id,))
            
            user_row = cursor.fetchone()
            conn.commit()
            conn.close()
            
            user = User(
                id=user_row[0],
                username=user_row[1],
                password_hash='',  # 不返回密码哈希
                role=user_row[2],
                bandwidth_limit=user_row[3],
                mac_address=user_row[4],
                created_at=datetime.fromisoformat(user_row[5]) if user_row[5] else None
            )
            
            # 记录更新日志
            self._log_user_action('update', username, True)
            
            return {
                'success': True,
                'message': '用户信息更新成功',
                'data': user.to_dict()
            }
            
        except sqlite3.Error as e:
            if 'conn' in locals() and conn:
                conn.rollback()
                conn.close()
            return {
                'success': False,
                'error': f'数据库错误: {str(e)}'
            }
        except Exception as e:
            if 'conn' in locals() and conn:
                conn.close()
            # 记录失败日志
            self._log_user_action('update', username, False, str(e))
            return {
                'success': False,
                'error': f'更新用户失败: {str(e)}'
            }
    
    def delete_user(self, user_id: int) -> Dict[str, Any]:
        """删除用户"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 获取用户信息
            cursor.execute('SELECT username, role FROM users WHERE id = ?', (user_id,))
            user_row = cursor.fetchone()
            
            if not user_row:
                conn.close()
                return {
                    'success': False,
                    'error': '用户不存在'
                }
            
            username, role = user_row
            
            # 防止删除admin用户
            if username == 'admin':
                conn.close()
                return {
                    'success': False,
                    'error': '不能删除管理员账户'
                }
            
            # 开始事务
            cursor.execute('BEGIN TRANSACTION')
            
            try:
                # 删除用户相关的策略
                cursor.execute('DELETE FROM policies WHERE username = ?', (username,))
                
                # 删除用户相关的谜题记录
                cursor.execute('DELETE FROM puzzle_attempts WHERE username = ?', (username,))
                
                # 删除用户
                cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
                
                # 提交事务
                conn.commit()
                
                # 记录删除日志
                self._log_user_action('delete', username, True)
                
                return {
                    'success': True,
                    'message': f'用户 {username} 已删除'
                }
                
            except Exception as e:
                conn.rollback()
                raise e
            finally:
                conn.close()
                
        except Exception as e:
            if 'conn' in locals() and conn:
                conn.close()
            # 记录失败日志
            self._log_user_action('delete', username, False, str(e))
            return {
                'success': False,
                'error': f'删除用户失败: {str(e)}'
            }
    
    def get_user_stats(self) -> Dict[str, Any]:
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
            
            # 带宽统计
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
            
            # 今日活跃用户（有登录或答题）
            today = datetime.now().strftime('%Y-%m-%d')
            cursor.execute('''
                SELECT COUNT(DISTINCT username) 
                FROM login_logs 
                WHERE DATE(login_time) = ? AND success = 1
            ''', (today,))
            today_active = cursor.fetchone()[0] or 0
            
            # 用户增长趋势（最近7天）
            week_ago = (datetime.now() - timedelta(days=6)).strftime('%Y-%m-%d')
            cursor.execute('''
                SELECT DATE(created_at) as date, COUNT(*) as new_users
                FROM users 
                WHERE DATE(created_at) >= ?
                GROUP BY DATE(created_at)
                ORDER BY date
            ''', (week_ago,))
            
            growth_data = []
            for row in cursor.fetchall():
                growth_data.append({
                    'date': row[0],
                    'new_users': row[1]
                })
            
            conn.close()
            
            return {
                'success': True,
                'data': {
                    'total_users': total_users,
                    'today_active_users': today_active,
                    'role_distribution': role_stats,
                    'bandwidth_stats': bandwidth_stats,
                    'growth_trend': growth_data
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'获取用户统计失败: {str(e)}'
            }
    
    def get_user_bandwidth_history(self, username: str, limit: int = 10) -> Dict[str, Any]:
        """获取用户带宽历史记录"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 检查用户是否存在
            cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
            if not cursor.fetchone():
                conn.close()
                return {
                    'success': False,
                    'error': '用户不存在'
                }
            
            # 获取带宽变更历史
            cursor.execute('''
                SELECT old_bandwidth, new_bandwidth, change_reason, change_time
                FROM bandwidth_history
                WHERE username = ?
                ORDER BY change_time DESC
                LIMIT ?
            ''', (username, limit))
            
            history = []
            for row in cursor.fetchall():
                history.append({
                    'old_bandwidth': row[0],
                    'new_bandwidth': row[1],
                    'change_reason': row[2],
                    'change_time': row[3]
                })
            
            conn.close()
            
            return {
                'success': True,
                'data': history
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'获取带宽历史失败: {str(e)}'
            }
    
    def apply_user_bandwidth_to_network(self, username: str) -> Dict[str, Any]:
        """将用户带宽限制应用到网络"""
        try:
            # 获取用户信息
            result = self.get_user_by_username(username)
            if not result['success']:
                return result
            
            user = result['data']
            mac_address = user.get('mac_address')
            bandwidth_limit = user.get('bandwidth_limit')
            
            if not mac_address:
                return {
                    'success': False,
                    'error': '用户没有设置MAC地址，无法应用带宽限制'
                }
            
            # 获取交换机
            switches = self.odl_service.get_switches()
            if not switches:
                return {
                    'success': False,
                    'error': '未找到可用的交换机'
                }
            
            # 简化处理：使用端口映射
            # 实际项目中应根据MAC地址学习到的端口来应用
            port_mapping = {
                'admin': 1,
                'staff': 2,
                'guest': 3,
                'video': 4,
                'iot': 5
            }
            
            port_no = port_mapping.get(user.get('role', 'guest'), 3)
            
            # 应用带宽限制
            switch_id = switches[0]['id']
            success, message = self.odl_service.set_bandwidth_limit(
                switch_id, port_no, bandwidth_limit
            )
            
            if success:
                # 记录策略
                conn = get_db_connection()
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO policies (username, switch_id, port_no, bandwidth_kbps, direction)
                    VALUES (?, ?, ?, ?, ?)
                ''', (username, switch_id, port_no, bandwidth_limit, 'ingress'))
                
                conn.commit()
                conn.close()
                
                return {
                    'success': True,
                    'message': f'带宽限制 {bandwidth_limit}kbps 已应用到端口 {port_no}',
                    'data': {
                        'username': username,
                        'port': port_no,
                        'bandwidth': bandwidth_limit
                    }
                }
            else:
                return {
                    'success': False,
                    'error': f'应用带宽限制失败: {message}'
                }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'应用带宽限制失败: {str(e)}'
            }
    
    def _log_login(self, username: str, success: bool, error_message: str = None):
        """记录登录日志"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO login_logs (username, success, error_message, login_time)
                VALUES (?, ?, ?, datetime('now'))
            ''', (username, success, error_message))
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"记录登录日志失败: {e}")
    
    def _log_user_action(self, action: str, username: str, success: bool, error_message: str = None):
        """记录用户操作日志"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO user_action_logs (action, username, success, error_message, action_time)
                VALUES (?, ?, ?, ?, datetime('now'))
            ''', (action, username, success, error_message))
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"记录用户操作日志失败: {e}")