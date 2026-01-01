from flask import request, jsonify
import re
from database import get_db_connection, hash_password, get_mac_by_username, get_user_bandwidth

def register_routes(app, odl_manager):
    """注册所有路由"""
    
    # 1. 首页
    @app.route('/')
    def index():
        return '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>SDN带宽管理系统</title>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body {
                    font-family: Arial, sans-serif;
                    margin: 20px;
                    background-color: #f5f5f5;
                    line-height: 1.6;
                }
                .container {
                    max-width: 1200px;
                    margin: 0 auto;
                    background: white;
                    padding: 30px;
                    border-radius: 10px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                }
                h1 {
                    color: #333;
                    border-bottom: 2px solid #4CAF50;
                    padding-bottom: 10px;
                    margin-bottom: 30px;
                }
                .section {
                    margin: 30px 0;
                    padding: 20px;
                    border: 1px solid #ddd;
                    border-radius: 5px;
                    background: #f9f9f9;
                }
                h2 {
                    color: #444;
                    margin-top: 0;
                    margin-bottom: 20px;
                }
                .form-group {
                    margin-bottom: 15px;
                }
                label {
                    display: inline-block;
                    width: 120px;
                    font-weight: bold;
                    margin-bottom: 5px;
                }
                input, select {
                    padding: 10px;
                    margin: 5px;
                    border: 1px solid #ccc;
                    border-radius: 4px;
                    width: 200px;
                    box-sizing: border-box;
                }
                button {
                    padding: 10px 20px;
                    margin: 5px;
                    background: #4CAF50;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    cursor: pointer;
                    font-size: 14px;
                    font-weight: bold;
                    transition: background 0.3s;
                }
                button:hover {
                    background: #45a049;
                }
                button.clear {
                    background: #f44336;
                }
                button.clear:hover {
                    background: #d32f2f;
                }
                .message {
                    margin: 10px 0;
                    padding: 10px;
                    border-radius: 4px;
                    border-left: 4px solid;
                }
                .success {
                    color: #2e7d32;
                    background: #e8f5e9;
                    border-color: #4CAF50;
                }
                .error {
                    color: #c62828;
                    background: #ffebee;
                    border-color: #f44336;
                }
                .info {
                    color: #1565c0;
                    background: #e3f2fd;
                    border-color: #2196F3;
                }
                .status-box {
                    padding: 15px;
                    margin: 10px 0;
                    border-radius: 5px;
                    font-weight: bold;
                    border-left: 4px solid;
                }
                .connected {
                    background: #e8f5e9;
                    color: #2e7d32;
                    border-color: #4CAF50;
                }
                .disconnected {
                    background: #ffebee;
                    color: #c62828;
                    border-color: #f44336;
                }
                table {
                    width: 100%;
                    border-collapse: collapse;
                    margin: 10px 0;
                }
                th, td {
                    border: 1px solid #ddd;
                    padding: 8px;
                    text-align: left;
                }
                th {
                    background-color: #f2f2f2;
                }
                tr:hover {
                    background-color: #f5f5f5;
                }
                .instructions {
                    background: #fff8e1;
                    border-left: 4px solid #ffc107;
                    padding: 15px;
                    margin: 20px 0;
                    border-radius: 4px;
                }
                .instructions h3 {
                    margin-top: 0;
                    color: #ff8f00;
                }
                .instructions ol {
                    margin: 10px 0;
                    padding-left: 20px;
                }
                .instructions li {
                    margin-bottom: 5px;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>SDN带宽管理系统</h1>
                
                <div class="instructions">
                    <h3>使用说明：</h3>
                    <ol>
                        <li>确保ODL控制器正在运行（默认：http://127.0.0.1:8181）</li>
                        <li>启动Mininet测试网络</li>
                        <li>测试ODL连接，确认控制器连接状态</li>
                        <li>登录用户（可使用admin/admin123）</li>
                        <li>设置带宽策略或参与猜谜赢取带宽</li>
                        <li>在Mininet中测试带宽限制效果</li>
                    </ol>
                </div>
                
                <div class="section">
                    <h2>1. 系统状态</h2>
                    <div id="status" class="status-box">正在检测ODL连接...</div>
                    <div class="form-group">
                        <button onclick="testODL()">测试ODL连接</button>
                        <button onclick="getSwitches()">查看交换机</button>
                        <button onclick="installDefaultFlows()">安装默认流表</button>
                    </div>
                    <div id="switch_info"></div>
                </div>
                
                <div class="section">
                    <h2>2. 用户登录</h2>
                    <div class="form-group">
                        <label for="login_username">用户名:</label>
                        <input type="text" id="login_username" placeholder="admin" value="admin">
                    </div>
                    <div class="form-group">
                        <label for="login_password">密码:</label>
                        <input type="password" id="login_password" placeholder="admin123" value="admin123">
                    </div>
                    <button onclick="login()">登录</button>
                    <div id="login_result"></div>
                </div>
                
                <div class="section">
                    <h2>3. 带宽策略管理</h2>
                    <div class="form-group">
                        <label for="policy_username">用户名:</label>
                        <input type="text" id="policy_username" placeholder="admin" value="admin">
                    </div>
                    <div class="form-group">
                        <label for="port_no">端口号:</label>
                        <input type="number" id="port_no" placeholder="1" value="1" min="1" max="48" style="width: 100px;">
                        <small>（1=admin, 2=staff, 3=guest, 4=video, 5=iot）</small>
                    </div>
                    <div class="form-group">
                        <label for="bandwidth">带宽(kbps):</label>
                        <input type="number" id="bandwidth" placeholder="10000" value="10000">
                        <small>（10000=10Mbps）</small>
                    </div>
                    <div class="form-group">
                        <button onclick="setBandwidth()">设置带宽</button>
                        <button onclick="clearBandwidth()" class="clear">清除带宽</button>
                    </div>
                    <div id="policy_result"></div>
                </div>
                
                <div class="section">
                    <h2>4. 🎯 带宽猜谜环节</h2>
                    <div class="instructions">
                        <h3>游戏规则：</h3>
                        <ul>
                            <li>回答网络技术相关谜题，赢取带宽奖励</li>
                            <li>每个谜题只能获得一次奖励</li>
                            <li>答对后带宽奖励会自动应用到您的账户</li>
                            <li>答案不区分大小写，但需要准确哦！</li>
                        </ul>
                    </div>
                    
                    <div class="form-group">
                        <label for="game_username">您的用户名:</label>
                        <input type="text" id="game_username" placeholder="admin" value="admin">
                    </div>
                    
                    <button onclick="loadPuzzles()">加载谜题</button>
                    
                    <div id="puzzles_container" style="margin-top: 20px;"></div>
                    
                    <div class="form-group">
                        <button onclick="viewMyHistory()">查看我的答题记录</button>
                    </div>
                    
                    <div id="game_result"></div>
                    <div id="history_display"></div>
                </div>
                
                <div class="section">
                    <h2>5. 用户管理</h2>
                    <div class="form-group">
                        <label for="new_username">用户名:</label>
                        <input type="text" id="new_username" placeholder="newuser">
                    </div>
                    <div class="form-group">
                        <label for="new_password">密码:</label>
                        <input type="password" id="new_password" placeholder="password">
                    </div>
                    <div class="form-group">
                        <label for="role">角色:</label>
                        <select id="role">
                            <option value="guest">访客</option>
                            <option value="staff">员工</option>
                            <option value="admin">管理员</option>
                            <option value="video">视频会议</option>
                            <option value="iot">IoT设备</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label for="new_bandwidth">带宽(kbps):</label>
                        <input type="number" id="new_bandwidth" value="10000">
                    </div>
                    <div class="form-group">
                        <label for="mac_address">MAC地址:</label>
                        <input type="text" id="mac_address" placeholder="00:00:00:00:00:60">
                    </div>
                    <button onclick="addUser()">添加用户</button>
                    <div id="user_result"></div>
                </div>
                
                <div class="section">
                    <h2>6. 信息查看</h2>
                    <button onclick="getUsers()">查看所有用户</button>
                    <button onclick="getPolicies()">查看所有策略</button>
                    <div id="info_display"></div>
                </div>
            </div>
            
            <script>
                // 测试ODL连接
                function testODL() {
                    fetch('/api/test/odl')
                        .then(response => response.json())
                        .then(data => {
                            const statusDiv = document.getElementById('status');
                            if (data.success) {
                                statusDiv.innerHTML = '✓ ODL控制器连接成功！<br>URL: ' + data.url;
                                statusDiv.className = 'status-box connected';
                            } else {
                                statusDiv.innerHTML = '✗ ODL控制器连接失败<br>错误: ' + data.message;
                                statusDiv.className = 'status-box disconnected';
                            }
                        })
                        .catch(error => {
                            document.getElementById('status').innerHTML = '✗ 连接测试失败: ' + error;
                            document.getElementById('status').className = 'status-box disconnected';
                        });
                }
                
                // 查看交换机
                function getSwitches() {
                    fetch('/api/switches')
                        .then(response => response.json())
                        .then(data => {
                            const switchDiv = document.getElementById('switch_info');
                            if (data.success && data.switches.length > 0) {
                                let html = '<div class="info"><h3>发现交换机:</h3>';
                                data.switches.forEach(switchInfo => {
                                    html += `<p><strong>${switchInfo.id}</strong> (IP: ${switchInfo.ip})</p>`;
                                });
                                html += '</div>';
                                switchDiv.innerHTML = html;
                            } else {
                                switchDiv.innerHTML = '<div class="error">未找到交换机，请检查ODL控制器连接</div>';
                            }
                        })
                        .catch(error => {
                            document.getElementById('switch_info').innerHTML = '<div class="error">获取交换机信息失败: ' + error + '</div>';
                        });
                }
                
                // 安装默认流表
                function installDefaultFlows() {
                    fetch('/api/install/default')
                        .then(response => response.json())
                        .then(data => {
                            const switchDiv = document.getElementById('switch_info');
                            if (data.success) {
                                switchDiv.innerHTML = '<div class="success">' + data.message + '</div>';
                            } else {
                                switchDiv.innerHTML = '<div class="error">' + data.message + '</div>';
                            }
                        })
                        .catch(error => {
                            document.getElementById('switch_info').innerHTML = '<div class="error">安装默认流表失败: ' + error + '</div>';
                        });
                }
                
                // 用户登录
                function login() {
                    const username = document.getElementById('login_username').value;
                    const password = document.getElementById('login_password').value;
                    
                    if (!username || !password) {
                        alert('请输入用户名和密码');
                        return;
                    }
                    
                    fetch('/api/auth/login', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({username: username, password: password})
                    })
                    .then(response => response.json())
                    .then(data => {
                        const resultDiv = document.getElementById('login_result');
                        if (data.success) {
                            resultDiv.innerHTML = `
                                <div class="success">
                                    ✓ 登录成功！<br>
                                    用户名: ${data.user.username}<br>
                                    角色: ${data.user.role}<br>
                                    带宽限制: ${data.user.bandwidth_limit}kbps<br>
                                    MAC地址: ${data.user.mac_address}
                                </div>
                            `;
                        } else {
                            resultDiv.innerHTML = `<div class="error">✗ 登录失败: ${data.error}</div>`;
                        }
                    })
                    .catch(error => {
                        document.getElementById('login_result').innerHTML = '<div class="error">登录请求失败: ' + error + '</div>';
                    });
                }
                
                // 设置带宽
                function setBandwidth() {
                    const username = document.getElementById('policy_username').value;
                    const portNo = document.getElementById('port_no').value;
                    const bandwidth = document.getElementById('bandwidth').value;
                    
                    if (!username || !portNo || !bandwidth) {
                        alert('请输入用户名、端口号和带宽');
                        return;
                    }
                    
                    fetch('/api/bandwidth/manual', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            username: username,
                            port_no: parseInt(portNo),
                            bandwidth_kbps: parseInt(bandwidth)
                        })
                    })
                    .then(response => response.json())
                    .then(data => {
                        const resultDiv = document.getElementById('policy_result');
                        if (data.success) {
                            resultDiv.innerHTML = `<div class="success">✓ ${data.message}</div>`;
                        } else {
                            resultDiv.innerHTML = `<div class="error">✗ ${data.error || data.message}</div>`;
                        }
                    })
                    .catch(error => {
                        document.getElementById('policy_result').innerHTML = '<div class="error">设置带宽失败: ' + error + '</div>';
                    });
                }
                
                // 清除带宽
                function clearBandwidth() {
                    const username = document.getElementById('policy_username').value;
                    const portNo = document.getElementById('port_no').value || '1';
                    
                    if (!username) {
                        alert('请输入用户名');
                        return;
                    }
                    
                    if (!confirm(`确定要清除端口 ${portNo} 的带宽限制吗？`)) {
                        return;
                    }
                    
                    fetch('/api/bandwidth/clear', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            username: username,
                            port_no: parseInt(portNo)
                        })
                    })
                    .then(response => response.json())
                    .then(data => {
                        const resultDiv = document.getElementById('policy_result');
                        if (data.success) {
                            resultDiv.innerHTML = `<div class="success">✓ ${data.message}</div>`;
                        } else {
                            resultDiv.innerHTML = `<div class="error">✗ ${data.error || data.message}</div>`;
                        }
                    })
                    .catch(error => {
                        document.getElementById('policy_result').innerHTML = '<div class="error">清除带宽失败: ' + error + '</div>';
                    });
                }
                
                // 加载谜题
                function loadPuzzles() {
                    const username = document.getElementById('game_username').value;
                    if (!username) {
                        alert('请输入您的用户名');
                        return;
                    }
                    
                    fetch('/api/puzzles/active')
                        .then(response => response.json())
                        .then(data => {
                            const container = document.getElementById('puzzles_container');
                            if (data.success && data.puzzles.length > 0) {
                                let html = '<div class="puzzles-list">';
                                data.puzzles.forEach(puzzle => {
                                    html += `
                                        <div class="puzzle-item" style="border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px;">
                                            <h4>谜题 #${puzzle.id} (奖励: ${puzzle.bandwidth_reward}kbps)</h4>
                                            <p><strong>${puzzle.question}</strong></p>
                                            <div class="form-group">
                                                <input type="text" id="answer_${puzzle.id}" placeholder="请输入您的答案" style="width: 300px;">
                                                <button onclick="submitAnswer(${puzzle.id}, '${username}')">提交答案</button>
                                            </div>
                                        </div>
                                    `;
                                });
                                html += '</div>';
                                container.innerHTML = html;
                            } else {
                                container.innerHTML = '<p>暂无可用谜题</p>';
                            }
                        })
                        .catch(error => {
                            console.error('加载谜题失败:', error);
                        });
                }
                
                // 提交答案
                function submitAnswer(puzzleId, username) {
                    const answerInput = document.getElementById(`answer_${puzzleId}`);
                    const userAnswer = answerInput.value.trim();
                    
                    if (!userAnswer) {
                        alert('请输入答案');
                        return;
                    }
                    
                    fetch('/api/puzzles/submit', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            username: username,
                            puzzle_id: puzzleId,
                            answer: userAnswer
                        })
                    })
                    .then(response => response.json())
                    .then(data => {
                        const resultDiv = document.getElementById('game_result');
                        if (data.success) {
                            if (data.correct) {
                                resultDiv.innerHTML = `
                                    <div class="success">
                                        ✓ ${data.message}<br>
                                        恭喜您获得了 ${data.awarded_bandwidth}kbps 带宽奖励！
                                    </div>
                                `;
                                answerInput.value = '';
                            } else {
                                resultDiv.innerHTML = `<div class="error">✗ ${data.message}</div>`;
                            }
                        } else {
                            resultDiv.innerHTML = `<div class="error">✗ ${data.error}</div>`;
                        }
                    })
                    .catch(error => {
                        document.getElementById('game_result').innerHTML = '<div class="error">提交失败，请检查网络连接</div>';
                    });
                }
                
                // 查看答题历史
                function viewMyHistory() {
                    const username = document.getElementById('game_username').value;
                    if (!username) {
                        alert('请输入您的用户名');
                        return;
                    }
                    
                    fetch(`/api/puzzles/history/${username}`)
                        .then(response => response.json())
                        .then(data => {
                            const historyDiv = document.getElementById('history_display');
                            if (data.success && data.history.length > 0) {
                                let html = '<div class="info"><h3>您的答题记录:</h3>';
                                html += '<table><tr><th>谜题</th><th>您的答案</th><th>结果</th><th>奖励带宽</th><th>答题时间</th></tr>';
                                data.history.forEach(record => {
                                    html += `
                                        <tr>
                                            <td>${record.question}</td>
                                            <td>${record.user_answer}</td>
                                            <td>${record.is_correct ? '✅正确' : '❌错误'}</td>
                                            <td>${record.awarded_bandwidth || 0}kbps</td>
                                            <td>${record.attempted_at}</td>
                                        </tr>
                                    `;
                                });
                                html += '</table></div>';
                                historyDiv.innerHTML = html;
                            } else {
                                historyDiv.innerHTML = '<div class="info">暂无答题记录</div>';
                            }
                        })
                        .catch(error => {
                            document.getElementById('history_display').innerHTML = '<div class="error">获取历史记录失败</div>';
                        });
                }
                
                // 添加用户
                function addUser() {
                    const username = document.getElementById('new_username').value;
                    const password = document.getElementById('new_password').value;
                    const role = document.getElementById('role').value;
                    const bandwidth = document.getElementById('new_bandwidth').value;
                    const mac = document.getElementById('mac_address').value;
                    
                    if (!username || !password) {
                        alert('请输入用户名和密码');
                        return;
                    }
                    
                    if (mac && !mac.match(/^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$/)) {
                        alert('请输入有效的MAC地址格式（如：00:00:00:00:00:60）');
                        return;
                    }
                    
                    fetch('/api/users/add', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            username: username,
                            password: password,
                            role: role,
                            bandwidth_limit: parseInt(bandwidth),
                            mac_address: mac
                        })
                    })
                    .then(response => response.json())
                    .then(data => {
                        const resultDiv = document.getElementById('user_result');
                        if (data.success) {
                            resultDiv.innerHTML = `<div class="success">✓ ${data.message}</div>`;
                            document.getElementById('new_username').value = '';
                            document.getElementById('new_password').value = '';
                            document.getElementById('mac_address').value = '';
                        } else {
                            resultDiv.innerHTML = `<div class="error">✗ ${data.error}</div>`;
                        }
                    })
                    .catch(error => {
                        document.getElementById('user_result').innerHTML = '<div class="error">添加用户失败: ' + error + '</div>';
                    });
                }
                
                // 查看所有用户
                function getUsers() {
                    fetch('/api/users')
                        .then(response => response.json())
                        .then(data => {
                            const displayDiv = document.getElementById('info_display');
                            if (data.success && data.users.length > 0) {
                                let html = '<div class="info"><h3>用户列表:</h3>';
                                html += '<table><tr><th>用户名</th><th>角色</th><th>带宽限制</th><th>MAC地址</th><th>创建时间</th></tr>';
                                data.users.forEach(user => {
                                    html += `<tr><td>${user.username}</td><td>${user.role}</td><td>${user.bandwidth_limit}kbps</td><td>${user.mac_address || '未设置'}</td><td>${user.created_at}</td></tr>`;
                                });
                                html += '</table></div>';
                                displayDiv.innerHTML = html;
                            } else {
                                displayDiv.innerHTML = '<div class="info">暂无用户</div>';
                            }
                        })
                        .catch(error => {
                            document.getElementById('info_display').innerHTML = '<div class="error">获取用户列表失败: ' + error + '</div>';
                        });
                }
                
                // 查看所有策略
                function getPolicies() {
                    fetch('/api/policies')
                        .then(response => response.json())
                        .then(data => {
                            const displayDiv = document.getElementById('info_display');
                            if (data.success && data.policies.length > 0) {
                                let html = '<div class="info"><h3>策略列表:</h3>';
                                html += '<table><tr><th>用户名</th><th>交换机</th><th>端口号</th><th>带宽限制</th><th>方向</th><th>创建时间</th></tr>';
                                data.policies.forEach(policy => {
                                    html += `<tr><td>${policy.username}</td><td>${policy.switch_id}</td><td>${policy.port_no}</td><td>${policy.bandwidth_kbps}kbps</td><td>${policy.direction}</td><td>${policy.created_at}</td></tr>`;
                                });
                                html += '</table></div>';
                                displayDiv.innerHTML = html;
                            } else {
                                displayDiv.innerHTML = '<div class="info">暂无策略</div>';
                            }
                        })
                        .catch(error => {
                            document.getElementById('info_display').innerHTML = '<div class="error">获取策略列表失败: ' + error + '</div>';
                        });
                }
                
                // 页面加载时自动测试ODL连接
                window.onload = function() {
                    testODL();
                };
            </script>
        </body>
        </html>
        '''

    # 2. 用户登录接口
    @app.route('/api/auth/login', methods=['POST'])
    def login():
        data = request.json
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        
        if not username or not password:
            return jsonify({'success': False, 'error': '用户名和密码不能为空'})
        
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('SELECT id, username, password_hash, role, bandwidth_limit, mac_address FROM users WHERE username = ?', (username,))
        user = c.fetchone()
        conn.close()
        
        if not user or user[2] != hash_password(password):
            return jsonify({'success': False, 'error': '用户名或密码错误'})
        
        user_id, username, _, role, bandwidth_limit, mac_address = user
        
        return jsonify({
            'success': True,
            'user': {
                'id': user_id,
                'username': username,
                'role': role,
                'bandwidth_limit': bandwidth_limit,
                'mac_address': mac_address
            }
        })

    # 3. 获取交换机信息
    @app.route('/api/switches', methods=['GET'])
    def get_switches():
        switches = odl_manager.get_switches()
        if not switches:
            return jsonify({'success': False, 'message': '未找到交换机'})
        
        return jsonify({'success': True, 'switches': switches})

    # 4. 手动设置带宽
    @app.route('/api/bandwidth/manual', methods=['POST'])
    def set_bandwidth_manual():
        data = request.json
        username = data.get('username')
        port_no = data.get('port_no')
        bandwidth_kbps = data.get('bandwidth_kbps')
        
        if not all([username, port_no, bandwidth_kbps]):
            return jsonify({'success': False, 'error': '缺少必要参数'})
        
        # 获取交换机
        switches = odl_manager.get_switches()
        if not switches:
            return jsonify({'success': False, 'error': '未找到交换机，请检查ODL控制器连接'})
        
        switch_id = switches[0]['id']
        
        # 设置带宽限制
        success, message = odl_manager.set_bandwidth_limit(switch_id, int(port_no), int(bandwidth_kbps))
        
        if success:
            # 保存策略到数据库
            try:
                conn = get_db_connection()
                c = conn.cursor()
                # 删除旧的策略
                c.execute('DELETE FROM policies WHERE username = ? AND port_no = ?', (username, port_no))
                # 插入新的策略
                c.execute('''
                    INSERT INTO policies (username, switch_id, port_no, bandwidth_kbps, direction) 
                    VALUES (?, ?, ?, ?, ?)
                ''', (username, switch_id, port_no, bandwidth_kbps, 'ingress'))
                conn.commit()
                conn.close()
            except Exception as e:
                print(f"保存策略失败: {e}")
        
        return jsonify({'success': success, 'message': message})

    # 5. 清除带宽限制
    @app.route('/api/bandwidth/clear', methods=['POST'])
    def clear_bandwidth():
        data = request.json
        username = data.get('username')
        port_no = data.get('port_no', 1)
        
        if not username:
            return jsonify({'success': False, 'error': '缺少用户名参数'})
        
        # 获取交换机
        switches = odl_manager.get_switches()
        if not switches:
            return jsonify({'success': False, 'error': '未找到交换机'})
        
        switch_id = switches[0]['id']
        
        # 清除带宽限制
        success, message = odl_manager.clear_bandwidth_limit(switch_id, int(port_no))
        
        if success:
            # 从数据库删除策略
            try:
                conn = get_db_connection()
                c = conn.cursor()
                c.execute('DELETE FROM policies WHERE username = ? AND port_no = ?', (username, port_no))
                conn.commit()
                conn.close()
            except Exception as e:
                print(f"删除策略失败: {e}")
        
        return jsonify({'success': success, 'message': message})

    # 6. 获取所有策略
    @app.route('/api/policies', methods=['GET'])
    def get_policies():
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('SELECT id, username, switch_id, port_no, bandwidth_kbps, direction, created_at FROM policies ORDER BY created_at DESC')
        policies = []
        for row in c.fetchall():
            policies.append({
                'id': row[0],
                'username': row[1],
                'switch_id': row[2],
                'port_no': row[3],
                'bandwidth_kbps': row[4],
                'direction': row[5],
                'created_at': row[6]
            })
        conn.close()
        return jsonify({'success': True, 'policies': policies})

    # 7. 获取所有用户
    @app.route('/api/users', methods=['GET'])
    def get_users():
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('SELECT id, username, role, bandwidth_limit, mac_address, created_at FROM users ORDER BY created_at DESC')
        users = []
        for row in c.fetchall():
            users.append({
                'id': row[0],
                'username': row[1],
                'role': row[2],
                'bandwidth_limit': row[3],
                'mac_address': row[4],
                'created_at': row[5]
            })
        conn.close()
        return jsonify({'success': True, 'users': users})

    # 8. 添加新用户
    @app.route('/api/users/add', methods=['POST'])
    def add_user():
        data = request.json
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        role = data.get('role', 'guest')
        bandwidth = int(data.get('bandwidth_limit', 10000))
        mac_address = data.get('mac_address', '').strip()
        
        if not username or not password:
            return jsonify({'success': False, 'error': '用户名和密码不能为空'})
        
        # 验证MAC地址格式
        if mac_address and not re.match(r'^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$', mac_address):
            return jsonify({'success': False, 'error': 'MAC地址格式不正确'})
        
        try:
            conn = get_db_connection()
            c = conn.cursor()
            password_hash = hash_password(password)
            c.execute('INSERT INTO users (username, password_hash, role, bandwidth_limit, mac_address) VALUES (?, ?, ?, ?, ?)',
                     (username, password_hash, role, bandwidth, mac_address))
            conn.commit()
            conn.close()
            return jsonify({'success': True, 'message': f'用户 {username} 添加成功'})
        except sqlite3.IntegrityError:
            return jsonify({'success': False, 'error': '用户名已存在'})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

    # 9. 测试ODL连接
    @app.route('/api/test/odl', methods=['GET'])
    def test_odl():
        if odl_manager.connected:
            return jsonify({
                'success': True,
                'connected': True,
                'message': 'ODL控制器连接成功',
                'url': odl_manager.base_url
            })
        else:
            return jsonify({
                'success': False,
                'connected': False,
                'message': 'ODL控制器连接失败',
                'url': odl_manager.base_url
            })

    # 10. 安装默认流表
    @app.route('/api/install/default', methods=['GET'])
    def install_default_flows():
        switches = odl_manager.get_switches()
        if not switches:
            return jsonify({'success': False, 'message': '未找到交换机'})
        
        switch_id = switches[0]['id']
        success, message = odl_manager.install_default_flows(switch_id)
        return jsonify({'success': success, 'message': message})

    # 11. 猜谜功能接口
    
    # 获取活跃谜题
    @app.route('/api/puzzles/active', methods=['GET'])
    def get_active_puzzles():
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('SELECT id, question, bandwidth_reward FROM puzzles WHERE is_active = 1 ORDER BY created_at DESC')
        puzzles = []
        for row in c.fetchall():
            puzzles.append({
                'id': row[0],
                'question': row[1],
                'bandwidth_reward': row[2]
            })
        conn.close()
        return jsonify({'success': True, 'puzzles': puzzles})

    # 提交谜题答案
    @app.route('/api/puzzles/submit', methods=['POST'])
    def submit_puzzle_answer():
        data = request.json
        username = data.get('username', '').strip()
        puzzle_id = data.get('puzzle_id')
        user_answer = data.get('answer', '').strip().lower()
        
        if not username or not puzzle_id or not user_answer:
            return jsonify({'success': False, 'error': '缺少必要参数'})
        
        conn = get_db_connection()
        c = conn.cursor()
        
        # 检查用户是否已经回答过这个谜题
        c.execute('SELECT id FROM puzzle_attempts WHERE username = ? AND puzzle_id = ? AND is_correct = 1', (username, puzzle_id))
        if c.fetchone():
            conn.close()
            return jsonify({'success': False, 'error': '您已经成功回答过这个谜题，不能重复获奖'})
        
        # 获取谜题正确答案和奖励
        c.execute('SELECT question, answer, bandwidth_reward FROM puzzles WHERE id = ? AND is_active = 1', (puzzle_id,))
        puzzle = c.fetchone()
        
        if not puzzle:
            conn.close()
            return jsonify({'success': False, 'error': '谜题不存在或已失效'})
        
        question, correct_answer, bandwidth_reward = puzzle
        is_correct = (user_answer == correct_answer.lower())
        
        # 记录答题尝试
        awarded_bandwidth = bandwidth_reward if is_correct else 0
        c.execute('''
            INSERT INTO puzzle_attempts (username, puzzle_id, user_answer, is_correct, awarded_bandwidth)
            VALUES (?, ?, ?, ?, ?)
        ''', (username, puzzle_id, user_answer, is_correct, awarded_bandwidth))
        
        # 如果回答正确，为用户增加带宽
        if is_correct:
            try:
                # 更新用户带宽限制
                c.execute('UPDATE users SET bandwidth_limit = bandwidth_limit + ? WHERE username = ?', 
                         (bandwidth_reward, username))
                
                # 获取用户当前的端口映射（简化处理，实际应根据MAC或其他标识）
                c.execute('SELECT mac_address FROM users WHERE username = ?', (username,))
                user = c.fetchone()
                
                if user and user[0]:
                    # 简化处理：使用用户名哈希确定端口
                    port_no = hash(username) % 6 + 1  # 端口1-6
                    
                    # 获取用户新的带宽限制
                    c.execute('SELECT bandwidth_limit FROM users WHERE username = ?', (username,))
                    new_bandwidth = c.fetchone()[0]
                    
                    # 应用新的带宽限制到网络设备
                    switches = odl_manager.get_switches()
                    if switches:
                        switch_id = switches[0]['id']
                        odl_manager.set_bandwidth_limit(switch_id, port_no, new_bandwidth)
                
                conn.commit()
                result = {
                    'success': True,
                    'correct': True,
                    'message': f'恭喜！回答正确！',
                    'awarded_bandwidth': bandwidth_reward
                }
            except Exception as e:
                conn.rollback()
                result = {
                    'success': False,
                    'error': f'奖励发放失败: {str(e)}'
                }
        else:
            conn.commit()
            result = {
                'success': True,
                'correct': False,
                'message': '答案不正确，请再想想看！'
            }
        
        conn.close()
        return jsonify(result)

    # 获取用户答题历史
    @app.route('/api/puzzles/history/<username>', methods=['GET'])
    def get_puzzle_history(username):
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('''
            SELECT p.question, pa.user_answer, pa.is_correct, 
                   pa.awarded_bandwidth, pa.attempted_at
            FROM puzzle_attempts pa
            JOIN puzzles p ON pa.puzzle_id = p.id
            WHERE pa.username = ?
            ORDER BY pa.attempted_at DESC
        ''', (username,))
        
        history = []
        for row in c.fetchall():
            history.append({
                'question': row[0],
                'user_answer': row[1],
                'is_correct': bool(row[2]),
                'awarded_bandwidth': row[3],
                'attempted_at': row[4]
            })
        
        conn.close()
        return jsonify({'success': True, 'history': history})

    # 12. 调试接口
    @app.route('/api/debug/network', methods=['GET'])
    def debug_network():
        switches = odl_manager.get_switches()
        
        debug_info = {
            'connected': odl_manager.connected,
            'odl_url': odl_manager.base_url,
            'switches_found': len(switches) if switches else 0,
            'switches': switches
        }
        
        return jsonify({'success': True, 'debug_info': debug_info})