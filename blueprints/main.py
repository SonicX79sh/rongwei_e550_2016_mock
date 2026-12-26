"""站点根路由。"""

from flask import Blueprint,current_app

bp = Blueprint('main', __name__)


@bp.route('/', methods=['GET', 'POST'])
def index():
    current_app.logger.info('test')
    return '荣威E550车机应答服务器仿真'


