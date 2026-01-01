import sqlite3
import hashlib
from datetime import datetime

def init_database():
    """初始化数据库"""
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # 创建用户表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(50) UNIQUE NOT NULL,
            password_hash VARCHAR(128) NOT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'guest',
            bandwidth_limit INTEGER NOT NULL DEFAULT 10000,
            mac_address VARCHAR(20),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建带宽策略表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS policies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(50) NOT NULL,
            switch_id VARCHAR(100) NOT NULL,
            port_no INTEGER NOT NULL,
            bandwidth_kbps INTEGER NOT NULL,
            direction VARCHAR(10) NOT NULL DEFAULT 'ingress',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
        )
    ''')
    
    # 创建谜题表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS puzzles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            answer VARCHAR(200) NOT NULL,
            bandwidth_reward INTEGER NOT NULL DEFAULT 1000,
            difficulty VARCHAR(10) DEFAULT 'easy',
            category VARCHAR(20) DEFAULT 'network',
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建谜题答题记录表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS puzzle_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(50) NOT NULL,
            puzzle_id INTEGER NOT NULL,
            user_answer VARCHAR(200) NOT NULL,
            is_correct BOOLEAN NOT NULL,
            awarded_bandwidth INTEGER DEFAULT 0,
            attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE,
            FOREIGN KEY (puzzle_id) REFERENCES puzzles(id) ON DELETE CASCADE
        )
    ''')
    
    # 创建登录日志表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS login_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(50) NOT NULL,
            success BOOLEAN NOT NULL,
            error_message TEXT,
            login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建用户操作日志表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_action_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action VARCHAR(20) NOT NULL,
            username VARCHAR(50) NOT NULL,
            success BOOLEAN NOT NULL,
            error_message TEXT,
            action_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建带宽变更历史表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bandwidth_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(50) NOT NULL,
            old_bandwidth INTEGER NOT NULL,
            new_bandwidth INTEGER NOT NULL,
            change_reason VARCHAR(100) NOT NULL,
            change_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
        )
    ''')
    
    # 创建谜题奖励记录表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS puzzle_rewards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            username VARCHAR(50) NOT NULL,
            puzzle_id INTEGER NOT NULL,
            bandwidth_awarded INTEGER NOT NULL,
            awarded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (attempt_id) REFERENCES puzzle_attempts(id) ON DELETE CASCADE,
            FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE,
            FOREIGN KEY (puzzle_id) REFERENCES puzzles(id) ON DELETE CASCADE
        )
    ''')
    
    # 创建默认管理员用户
    def hash_password(password):
        return hashlib.sha256(password.encode()).hexdigest()
    
    cursor.execute('SELECT id FROM users WHERE username = ?', ('admin',))
    if not cursor.fetchone():
        cursor.execute('''
            INSERT INTO users (username, password_hash, role, bandwidth_limit, mac_address)
            VALUES (?, ?, ?, ?, ?)
        ''', ('admin', hash_password('admin123'), 'admin', 100000, '00:00:00:00:00:01'))
    
    # 创建示例谜题
    default_puzzles = [
        ('TCP协议工作在OSI模型的哪一层？', '传输层', 1000, 'easy', 'network'),
        ('HTTP协议默认使用哪个端口？', '80', 1500, 'easy', 'network'),
        ('IPv4地址有多少位？', '32', 1000, 'easy', 'network'),
        ('SDN的全称是什么？', '软件定义网络', 2000, 'medium', 'sdn'),
        ('OpenFlow协议默认使用哪个端口？', '6653', 2500, 'medium', 'sdn'),
        ('ODL控制器的默认用户名和密码是什么？', 'admin/admin', 2000, 'easy', 'sdn'),
        ('子网掩码255.255.255.0对应的CIDR表示法是什么？', '/24', 2000, 'medium', 'network'),
        ('BGP协议属于哪一类路由协议？', '外部网关协议', 3000, 'hard', 'network'),
        ('VLAN的主要作用是什么？', '虚拟局域网划分', 2500, 'medium', 'network'),
        ('QoS是什么的缩写？', '服务质量', 1500, 'easy', 'network')
    ]
    
    for puzzle in default_puzzles:
        cursor.execute('SELECT id FROM puzzles WHERE question = ?', (puzzle[0],))
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO puzzles (question, answer, bandwidth_reward, difficulty, category, is_active)
                VALUES (?, ?, ?, ?, ?, 1)
            ''', puzzle)
    
    # 创建其他示例用户
    example_users = [
        ('staff1', 'staff123', 'staff', 50000, '00:00:00:00:00:02'),
        ('staff2', 'staff123', 'staff', 50000, '00:00:00:00:00:03'),
        ('guest1', 'guest123', 'guest', 10000, '00:00:00:00:00:04'),
        ('guest2', 'guest123', 'guest', 10000, '00:00:00:00:00:05'),
        ('video_user', 'video123', 'video', 80000, '00:00:00:00:00:06'),
        ('iot_device', 'iot123', 'iot', 2000, '00:00:00:00:00:07')
    ]
    
    for user in example_users:
        cursor.execute('SELECT id FROM users WHERE username = ?', (user[0],))
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO users (username, password_hash, role, bandwidth_limit, mac_address)
                VALUES (?, ?, ?, ?, ?)
            ''', (user[0], hash_password(user[1]), user[2], user[3], user[4]))
    
    conn.commit()
    conn.close()
    print("数据库初始化完成！")

if __name__ == '__main__':
    init_database()