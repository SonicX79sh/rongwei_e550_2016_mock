"""应用入口：application factory。

把原来写在单文件里的路由按业务拆到 blueprints/ 下，
这里只负责创建 app、加载配置、初始化扩展、注册蓝图。
"""

from flask import Flask,request
import db
from config import Config

import os,logging,datetime
from logging.handlers import TimedRotatingFileHandler

from blueprints.main import bp as main_bp #首页

from blueprints.ivoka_weather import bp as ivoka_weather_bp #天气/坐标
from blueprints.ivoka_tservice import bp as ivoka_tservice_bp #假日/保险/版本
from blueprints.ivoka_ota import bp as ivoka_ota_bp #ota升级
from blueprints.ivoka_vca import bp as ivoka_vca_bp #车辆行驶信息

from blueprints.qingting_fm import bp as qingting_fm_bp #fm相关
from blueprints.qingting_radio import bp as qingting_radio_bp #radiopy app.py相关

from blueprints.baidu_radio import bp as baidu_radio_bp #歌单
from blueprints.baidu_scene import bp as baidu_scene_bp #分类
from blueprints.baidu_search import bp as baidu_search_bp #搜索
from blueprints.baidu_song import bp as baidu_song_bp #关联歌单
from blueprints.baidu_cube import bp as baidu_cube_bp #互动

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")

def setup_logging():
    os.makedirs(LOG_DIR, exist_ok=True)

    fmt = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    screen = logging.StreamHandler()
    screen.setLevel(logging.INFO)
    screen.setFormatter(fmt)

    file_handler = TimedRotatingFileHandler(
        os.path.join(LOG_DIR, "app.log"),
        when="midnight",               # 按天切
        interval=1,                    # 每 1 天
        atTime=datetime.time(0, 0, 0), # 切分时刻，仅 when=midnight/W 生效
        backupCount=7,                 # 保留 7 份历史
        encoding="utf-8",
        delay=False,
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(fmt)
    file_handler.suffix = "%Y-%m-%d"   # 归档名：app.log.2026-12-17

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.handlers.clear()              # 防止重复调用时挂上多份处理器
    root.addHandler(screen)
    root.addHandler(file_handler)


def create_app(config_class=Config):
    #读取配置
    static_folder = config_class.STATIC_FOLDER
    static_url_path = config_class.STATIC_URL_PATH

    app = Flask(
        __name__,
        static_folder=static_folder,
        static_url_path=static_url_path,
    )
    app.config.from_object(config_class)
    app.json.ensure_ascii = config_class.JSON_AS_ASCII  # ASCII 转义
    app.json.sort_keys = False #关闭排序

    # 初始化数据库扩展（注册 teardown 钩子）
    db.init_app(app)

    # 注册各业务蓝图
    app.register_blueprint(main_bp) #/

    app.register_blueprint(ivoka_weather_bp) #天气
    app.register_blueprint(ivoka_tservice_bp) #车机服务
    app.register_blueprint(ivoka_ota_bp) #ota升级
    app.register_blueprint(ivoka_vca_bp) #行车数据

    app.register_blueprint(qingting_radio_bp) #在线电台
    app.register_blueprint(qingting_fm_bp) #FM电台

    app.register_blueprint(baidu_radio_bp) #文件url
    app.register_blueprint(baidu_scene_bp) #歌单
    app.register_blueprint(baidu_search_bp) #搜索歌曲
    app.register_blueprint(baidu_song_bp) #歌曲信息
    app.register_blueprint(baidu_cube_bp) #cube

    return app

setup_logging()
app = create_app()

@app.errorhandler(404)
def handle_404(e):
    return {"code": 404, "msg": "接口不存在", "path": request.path}, 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8899, debug=True)
