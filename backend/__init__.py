# 这个文件确保backend目录被识别为Python包
from .app import create_app

__version__ = '1.0.0'
__all__ = ['create_app']