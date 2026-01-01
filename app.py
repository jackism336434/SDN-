from flask import Flask
from flask_cors import CORS
from database import init_db
from odl_manager import ODLBandwidthManager
from routes import register_routes

# 创建Flask应用
app = Flask(__name__)
CORS(app, supports_credentials=True, origins=["http://localhost:3000", "http://localhost:5000"])

# 创建ODL管理器实例
odl_manager = ODLBandwidthManager()

# 注册路由
register_routes(app, odl_manager)

if __name__ == '__main__':
    print("=" * 60)
    print("SDN带宽管理系统启动")
    print("=" * 60)
    
    # 初始化数据库
    init_db()
    
    # 显示默认用户信息
    print("\n默认用户:")
    print("  admin/admin123  - 管理员 - 50Mbps - MAC: 00:00:00:00:00:10 - 端口: 1")
    print("  staff/staff123  - 员工   - 20Mbps - MAC: 00:00:00:00:00:20 - 端口: 2")
    print("  guest/guest123  - 访客   - 5Mbps  - MAC: 00:00:00:00:00:30 - 端口: 3")
    print("  video/video123  - 视频会议 - 100Mbps - MAC: 00:00:00:00:00:40 - 端口: 4")
    print("  iot/iot123      - IoT设备 - 2Mbps  - MAC: 00:00:00:00:00:50 - 端口: 5")
    
    print("\n猜谜功能已启用，答对谜题可赢取带宽奖励！")
    print("\n使用说明:")
    print("  1. 确保OpenDaylight控制器正在运行 (默认: http://127.0.0.1:8181)")
    print("  2. 访问 http://localhost:5000 管理带宽策略")
    print("  3. 首先点击'安装默认流表'确保网络连通性")
    print("  4. 登录后可以设置带宽策略或参与猜谜环节")
    print("=" * 60)
    
    # 启动Flask应用
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)