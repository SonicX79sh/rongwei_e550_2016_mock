"""站点根路由。"""

from flask import Blueprint,jsonify

bp = Blueprint('baidu_cube', __name__)

#未捕获交互信息,返回空字段
@bp.route('/rest/2.0/music/cube/tactics')
@bp.route('/rest/2.0/music/cube/start')
@bp.route('/rest/2.0/music/cube/material')
@bp.route('/rest/2.0/music/cube')
def index():
    return jsonify({
        'error_code':0,
        'error_msg':'not implemented',
        'result':{}
    })
