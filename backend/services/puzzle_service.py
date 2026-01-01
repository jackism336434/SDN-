from typing import Dict, List, Tuple, Optional, Any
import random
from datetime import datetime
from database import get_db_connection
from models.models import Puzzle, PuzzleAttempt, User

class PuzzleService:
    """谜题服务"""
    
    def __init__(self):
        self.default_puzzles = [
            {
                'question': 'TCP协议工作在OSI模型的哪一层？',
                'answer': '传输层',
                'bandwidth_reward': 1000,
                'difficulty': 'easy',
                'category': 'network'
            },
            {
                'question': 'HTTP协议默认使用哪个端口？',
                'answer': '80',
                'bandwidth_reward': 1500,
                'difficulty': 'easy',
                'category': 'network'
            },
            {
                'question': 'IPv4地址有多少位？',
                'answer': '32',
                'bandwidth_reward': 1000,
                'difficulty': 'easy',
                'category': 'network'
            },
            {
                'question': 'SDN的全称是什么？',
                'answer': '软件定义网络',
                'bandwidth_reward': 2000,
                'difficulty': 'medium',
                'category': 'sdn'
            },
            {
                'question': 'OpenFlow协议默认使用哪个端口？',
                'answer': '6653',
                'bandwidth_reward': 2500,
                'difficulty': 'medium',
                'category': 'sdn'
            },
            {
                'question': 'ODL控制器的默认用户名和密码是什么？',
                'answer': 'admin/admin',
                'bandwidth_reward': 2000,
                'difficulty': 'easy',
                'category': 'sdn'
            }
        ]
    
    def initialize_default_puzzles(self) -> bool:
        """初始化默认谜题"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 检查是否已有谜题
            cursor.execute('SELECT COUNT(*) FROM puzzles')
            count = cursor.fetchone()[0]
            
            if count == 0:
                for puzzle in self.default_puzzles:
                    cursor.execute('''
                        INSERT INTO puzzles (question, answer, bandwidth_reward, difficulty, category, is_active)
                        VALUES (?, ?, ?, ?, ?, 1)
                    ''', (
                        puzzle['question'],
                        puzzle['answer'],
                        puzzle['bandwidth_reward'],
                        puzzle['difficulty'],
                        puzzle['category']
                    ))
                
                conn.commit()
                print(f"已添加 {len(self.default_puzzles)} 个默认谜题")
            
            conn.close()
            return True
            
        except Exception as e:
            print(f"初始化默认谜题失败: {e}")
            return False
    
    def get_active_puzzles(self) -> List[Dict[str, Any]]:
        """获取活跃的谜题"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, question, bandwidth_reward, difficulty, category, created_at
                FROM puzzles 
                WHERE is_active = 1 
                ORDER BY difficulty, created_at
            ''')
            
            puzzles = []
            for row in cursor.fetchall():
                puzzle = {
                    'id': row[0],
                    'question': row[1],
                    'bandwidth_reward': row[2],
                    'difficulty': row[3],
                    'category': row[4],
                    'created_at': row[5]
                }
                puzzles.append(puzzle)
            
            conn.close()
            return puzzles
            
        except Exception as e:
            print(f"获取活跃谜题失败: {e}")
            return []
    
    def get_puzzle_by_id(self, puzzle_id: int) -> Optional[Dict[str, Any]]:
        """根据ID获取谜题（包含答案）"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, question, answer, bandwidth_reward, difficulty, category, is_active, created_at
                FROM puzzles WHERE id = ?
            ''', (puzzle_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'id': row[0],
                    'question': row[1],
                    'answer': row[2],
                    'bandwidth_reward': row[3],
                    'difficulty': row[4],
                    'category': row[5],
                    'is_active': bool(row[6]),
                    'created_at': row[7]
                }
            else:
                return None
                
        except Exception as e:
            print(f"获取谜题失败: {e}")
            return None
    
    def submit_answer(self, username: str, puzzle_id: int, user_answer: str) -> Dict[str, Any]:
        """提交谜题答案"""
        try:
            # 验证输入
            if not username or not user_answer:
                return {
                    'success': False,
                    'error': '用户名和答案不能为空'
                }
            
            # 清理用户答案
            user_answer_clean = user_answer.strip().lower()
            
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
            
            # 检查谜题是否存在且活跃
            puzzle = self.get_puzzle_by_id(puzzle_id)
            if not puzzle or not puzzle['is_active']:
                conn.close()
                return {
                    'success': False,
                    'error': '谜题不存在或已失效'
                }
            
            # 检查用户是否已经正确回答过这个谜题
            cursor.execute('''
                SELECT id, is_correct FROM puzzle_attempts 
                WHERE username = ? AND puzzle_id = ?
                ORDER BY attempted_at DESC
            ''', (username, puzzle_id))
            
            previous_attempts = cursor.fetchall()
            
            for attempt in previous_attempts:
                if attempt[1]:  # is_correct = True
                    conn.close()
                    return {
                        'success': False,
                        'error': '您已经成功回答过这个谜题，不能重复获奖'
                    }
            
            # 检查答案
            correct_answer = puzzle['answer'].lower()
            is_correct = (user_answer_clean == correct_answer)
            
            # 计算奖励
            awarded_bandwidth = puzzle['bandwidth_reward'] if is_correct else 0
            
            # 记录答题尝试
            cursor.execute('''
                INSERT INTO puzzle_attempts (username, puzzle_id, user_answer, is_correct, awarded_bandwidth)
                VALUES (?, ?, ?, ?, ?)
            ''', (username, puzzle_id, user_answer_clean, is_correct, awarded_bandwidth))
            
            attempt_id = cursor.lastrowid
            
            # 如果回答正确，更新用户带宽
            if is_correct:
                try:
                    # 更新用户带宽
                    cursor.execute('''
                        UPDATE users 
                        SET bandwidth_limit = bandwidth_limit + ? 
                        WHERE username = ?
                    ''', (awarded_bandwidth, username))
                    
                    # 记录带宽增加历史
                    cursor.execute('''
                        INSERT INTO bandwidth_history (username, old_bandwidth, new_bandwidth, change_reason)
                        SELECT ?, bandwidth_limit - ?, bandwidth_limit, '谜题奖励'
                        FROM users WHERE username = ?
                    ''', (username, awarded_bandwidth, username))
                    
                    # 获取新的带宽值
                    cursor.execute('SELECT bandwidth_limit FROM users WHERE username = ?', (username,))
                    new_bandwidth = cursor.fetchone()[0]
                    
                    # 记录奖励详情
                    cursor.execute('''
                        INSERT INTO puzzle_rewards (attempt_id, username, puzzle_id, bandwidth_awarded)
                        VALUES (?, ?, ?, ?)
                    ''', (attempt_id, username, puzzle_id, awarded_bandwidth))
                    
                except Exception as update_error:
                    conn.rollback()
                    conn.close()
                    return {
                        'success': False,
                        'error': f'更新用户带宽失败: {update_error}'
                    }
            
            conn.commit()
            
            # 获取用户尝试次数
            cursor.execute('SELECT COUNT(*) FROM puzzle_attempts WHERE username = ? AND puzzle_id = ?', 
                         (username, puzzle_id))
            attempt_count = cursor.fetchone()[0]
            
            # 获取用户总奖励
            cursor.execute('SELECT SUM(awarded_bandwidth) FROM puzzle_attempts WHERE username = ? AND is_correct = 1', 
                         (username,))
            total_reward = cursor.fetchone()[0] or 0
            
            conn.close()
            
            if is_correct:
                return {
                    'success': True,
                    'correct': True,
                    'message': f'恭喜！回答正确！您获得了 {awarded_bandwidth}kbps 带宽奖励。',
                    'data': {
                        'awarded_bandwidth': awarded_bandwidth,
                        'total_reward': total_reward,
                        'attempt_count': attempt_count,
                        'puzzle_id': puzzle_id
                    }
                }
            else:
                return {
                    'success': True,
                    'correct': False,
                    'message': '答案不正确，请再想想看！',
                    'data': {
                        'attempt_count': attempt_count,
                        'puzzle_id': puzzle_id
                    }
                }
                
        except Exception as e:
            if 'conn' in locals():
                conn.rollback()
                conn.close()
            return {
                'success': False,
                'error': f'提交答案失败: {str(e)}'
            }
    
    def get_user_history(self, username: str) -> List[Dict[str, Any]]:
        """获取用户答题历史"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    pa.id,
                    p.question,
                    pa.user_answer,
                    pa.is_correct,
                    pa.awarded_bandwidth,
                    pa.attempted_at,
                    p.difficulty,
                    p.category
                FROM puzzle_attempts pa
                JOIN puzzles p ON pa.puzzle_id = p.id
                WHERE pa.username = ?
                ORDER BY pa.attempted_at DESC
                LIMIT 50
            ''', (username,))
            
            history = []
            for row in cursor.fetchall():
                history.append({
                    'id': row[0],
                    'question': row[1],
                    'user_answer': row[2],
                    'is_correct': bool(row[3]),
                    'awarded_bandwidth': row[4],
                    'attempted_at': row[5],
                    'difficulty': row[6],
                    'category': row[7]
                })
            
            conn.close()
            return history
            
        except Exception as e:
            print(f"获取用户历史失败: {e}")
            return []
    
    def get_user_stats(self, username: str) -> Dict[str, Any]:
        """获取用户谜题统计数据"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 总尝试次数
            cursor.execute('SELECT COUNT(*) FROM puzzle_attempts WHERE username = ?', (username,))
            total_attempts = cursor.fetchone()[0]
            
            # 正确次数
            cursor.execute('SELECT COUNT(*) FROM puzzle_attempts WHERE username = ? AND is_correct = 1', (username,))
            correct_attempts = cursor.fetchone()[0]
            
            # 总奖励带宽
            cursor.execute('SELECT SUM(awarded_bandwidth) FROM puzzle_attempts WHERE username = ? AND is_correct = 1', (username,))
            total_reward = cursor.fetchone()[0] or 0
            
            # 各难度正确率
            difficulty_stats = {}
            cursor.execute('''
                SELECT p.difficulty, 
                       COUNT(*) as total,
                       SUM(CASE WHEN pa.is_correct = 1 THEN 1 ELSE 0 END) as correct
                FROM puzzle_attempts pa
                JOIN puzzles p ON pa.puzzle_id = p.id
                WHERE pa.username = ?
                GROUP BY p.difficulty
            ''', (username,))
            
            for row in cursor.fetchall():
                difficulty = row[0]
                total = row[1]
                correct = row[2]
                accuracy = (correct / total * 100) if total > 0 else 0
                difficulty_stats[difficulty] = {
                    'total': total,
                    'correct': correct,
                    'accuracy': round(accuracy, 1)
                }
            
            # 最近答题时间
            cursor.execute('''
                SELECT attempted_at FROM puzzle_attempts 
                WHERE username = ? 
                ORDER BY attempted_at DESC 
                LIMIT 1
            ''', (username,))
            last_attempt = cursor.fetchone()
            
            conn.close()
            
            return {
                'total_attempts': total_attempts,
                'correct_attempts': correct_attempts,
                'accuracy_rate': (correct_attempts / total_attempts * 100) if total_attempts > 0 else 0,
                'total_reward': total_reward,
                'difficulty_stats': difficulty_stats,
                'last_attempt': last_attempt[0] if last_attempt else None
            }
            
        except Exception as e:
            print(f"获取用户统计失败: {e}")
            return {}
    
    def get_puzzle_stats(self) -> Dict[str, Any]:
        """获取谜题总体统计数据"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 总谜题数
            cursor.execute('SELECT COUNT(*) FROM puzzles WHERE is_active = 1')
            total_puzzles = cursor.fetchone()[0]
            
            # 总答题次数
            cursor.execute('SELECT COUNT(*) FROM puzzle_attempts')
            total_attempts = cursor.fetchone()[0]
            
            # 总正确次数
            cursor.execute('SELECT COUNT(*) FROM puzzle_attempts WHERE is_correct = 1')
            total_correct = cursor.fetchone()[0]
            
            # 总奖励带宽
            cursor.execute('SELECT SUM(awarded_bandwidth) FROM puzzle_attempts')
            total_bandwidth_awarded = cursor.fetchone()[0] or 0
            
            # 参与用户数
            cursor.execute('SELECT COUNT(DISTINCT username) FROM puzzle_attempts')
            unique_users = cursor.fetchone()[0]
            
            # 最受欢迎的谜题
            cursor.execute('''
                SELECT p.id, p.question, COUNT(pa.id) as attempt_count
                FROM puzzle_attempts pa
                JOIN puzzles p ON pa.puzzle_id = p.id
                GROUP BY p.id, p.question
                ORDER BY attempt_count DESC
                LIMIT 1
            ''')
            most_popular = cursor.fetchone()
            
            conn.close()
            
            return {
                'total_puzzles': total_puzzles,
                'total_attempts': total_attempts,
                'total_correct': total_correct,
                'accuracy_rate': (total_correct / total_attempts * 100) if total_attempts > 0 else 0,
                'total_bandwidth_awarded': total_bandwidth_awarded,
                'unique_users': unique_users,
                'most_popular': {
                    'id': most_popular[0],
                    'question': most_popular[1],
                    'attempt_count': most_popular[2]
                } if most_popular else None
            }
            
        except Exception as e:
            print(f"获取谜题统计失败: {e}")
            return {}