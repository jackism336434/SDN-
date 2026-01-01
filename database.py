import hashlib
import os
import sqlite3
def init_db():
    """初始化数据库"""
    # 如果数据库存在，先删除（仅用于测试）
    if os.path.exists('users.db'):
        os.remove('users.db')
    
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    # 创建用户表
    c.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            bandwidth_limit INTEGER DEFAULT 10000,
            mac_address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建策略表
    c.execute('''
        CREATE TABLE policies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            switch_id TEXT NOT NULL,
            port_no INTEGER NOT NULL,
            bandwidth_kbps INTEGER NOT NULL,
            direction TEXT DEFAULT 'ingress',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建谜题表
    c.execute('''
        CREATE TABLE puzzles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            bandwidth_reward INTEGER NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建用户答题记录表
    c.execute('''
        CREATE TABLE puzzle_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            puzzle_id INTEGER NOT NULL,
            user_answer TEXT NOT NULL,
            is_correct BOOLEAN NOT NULL,
            awarded_bandwidth INTEGER DEFAULT 0,
            attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (puzzle_id) REFERENCES puzzles (id)
        )
    ''')
    
    # 插入示例用户
    users = [
        ('admin', 'admin123', 'admin', 50000, '00:00:00:00:00:10'),
        ('staff', 'staff123', 'staff', 20000, '00:00:00:00:00:20'),
        ('guest', 'guest123', 'guest', 5000, '00:00:00:00:00:30'),
        ('video', 'video123', 'video', 100000, '00:00:00:00:00:40'),
        ('iot', 'iot123', 'iot', 2000, '00:00:00:00:00:50')
    ]
    
    for username, password, role, bandwidth, mac in users:
        password_hash = hash_password(password)
        c.execute('''
            INSERT INTO users (username, password_hash, role, bandwidth_limit, mac_address)
            VALUES (?, ?, ?, ?, ?)
        ''', (username, password_hash, role, bandwidth, mac))
    
    # 插入示例谜题
    sample_puzzles = [
        ('我在你身边，但你看不见。我能通过你，但你不觉。没有我，网络不通。我是谁？', '数据', 5000),
        ('开头是"Open"，结尾是"Light"，中间控制流表，网络由我管。我是？', 'OpenDaylight', 10000),
        ('有端口，能转发，听令控制器，流表在我家。我是？', '交换机', 3000),
        ('不是水表不是电表，却能控制流量大小。网络世界我掌管，公平分配不争吵。我是？', '流表', 4000),
        ('TCP、UDP都是我兄弟，三次握手建立连接。可靠传输我负责，网络基础不可缺。我是？', 'TCP', 6000)
    ]
    
    for question, answer, reward in sample_puzzles:
        c.execute('''
            INSERT OR IGNORE INTO puzzles (question, answer, bandwidth_reward) 
            VALUES (?, ?, ?)
        ''', (question, answer, reward))
    
    conn.commit()
    conn.close()
    print("✓ 数据库初始化完成")

def hash_password(password):
    """密码哈希函数"""
    return hashlib.sha256(password.encode()).hexdigest()

def get_db_connection():
    """获取数据库连接"""
    return sqlite3.connect('users.db')

def get_mac_by_username(username):
    """根据用户名获取MAC地址"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT mac_address FROM users WHERE username = ?', (username,))
    result = c.fetchone()
    conn.close()
    return result[0] if result else None

def get_user_bandwidth(username):
    """获取用户带宽限制"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT bandwidth_limit FROM users WHERE username = ?', (username,))
    result = c.fetchone()
    conn.close()
    return result[0] if result else 0
