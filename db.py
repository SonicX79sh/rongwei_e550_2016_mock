"""数据库访问模块。

把原来散落在单体脚本里的 get_db / close_connection / teardown 逻辑
收敛到一个独立模块，并以 Flask 扩展的惯例提供 init_app(app)。
"""

import sqlite3

from flask import current_app, g


def get_db():
    """获取当前请求上下文内的数据库连接（惰性创建，复用）。"""
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(current_app.config['DATABASE'])
        db.row_factory = sqlite3.Row          # 让查询结果支持按列名访问
        db.execute('PRAGMA journal_mode=WAL')
    return db


def close_db(exception=None):
    """请求结束（应用上下文销毁）时关闭连接。"""
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_app(app):
    """在应用实例上注册数据库相关的钩子。"""
    app.teardown_appcontext(close_db)
