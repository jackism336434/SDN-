from flask import Flask
from flask_cors import CORS
import config
from routes import auth, bandwidth, puzzles, users, system

def create_app():
    app = Flask(__name__)
    
    # 配置
    app.config.from_object(config)
    
    # 启用CORS（前端开发用）
    CORS(app)
    
    # 注册蓝图
    app.register_blueprint(auth.bp, url_prefix='/api/auth')
    app.register_blueprint(bandwidth.bp, url_prefix='/api/bandwidth')
    app.register_blueprint(puzzles.bp, url_prefix='/api/puzzles')
    app.register_blueprint(users.bp, url_prefix='/api/users')
    app.register_blueprint(system.bp, url_prefix='/api')
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)