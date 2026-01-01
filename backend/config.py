import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-me'
    DATABASE = os.path.join(os.path.dirname(__file__), 'database.db')
    ODL_BASE_URL = 'http://127.0.0.1:8181'
    ODL_USERNAME = 'admin'
    ODL_PASSWORD = 'admin'