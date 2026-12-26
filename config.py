"""应用配置。

集中管理配置项，方便在 application factory 中通过 from_object 加载，
也便于在不同环境（开发/生产）间切换。
"""


class Config:
    # 数据库路径（相对启动目录）
    DATABASE = r'./extend/baidumusic_rw.sqlite3'

    # Flask>=2.3 通过 app.json.ensure_ascii 控制，这里保留一个兼容旧版本的开关
    JSON_AS_ASCII = False

    STATIC_FOLDER = 'public'
    STATIC_URL_PATH = ''
