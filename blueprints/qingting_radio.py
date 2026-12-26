"""站点根路由。"""

from flask import Blueprint,request,jsonify,abort,redirect
import urllib.parse
from db import get_db

bp = Blueprint('qingting_radio', __name__)

MUSIC_HOST = "http://qd.qingting.fm/"

class TypeList:
    typeId={
       285:"百事通",
       521:"小说",
       525:"主播SHOW",
       527:"相声小品",  #
       529:"情感",
       531:"历史",
       533:"商业财经",  #
       535:"科技",      #
       537:"教育",
       539:"健康生活",
       543:"懒人英语",
       545:"新闻",      #
       547:"娱乐",      #
       1585:"公开课",
       1599:"儿童有声", #
       1737:"校园之声",
       2733:"热门专题", #
       3221:"游戏",
       3238:"体育",     #
       3251:"脱口秀",   #
       3276:"戏曲",
       3302:"军事",
       3330:"女性",
       3385:"汽车",
       3427:"动漫",
       3588:"电影", 
    }
    @classmethod
    def get_type(self, pid):
        return self.typeId.get(pid,'未知')


#根据分类id获得网络电台
#http://api.qingting.fm/api/qinggan/qtradiov4/items?id=<catId>&curpage=1&pagesize=20
@bp.route('/api/qinggan/qtradiov4/items')
def radioMMS_Items():
    def build_item(fn, catid):
        return {
            **fn,                                        # 等价于 PHP 里 $fn 原样保留
            'thumb': MUSIC_HOST + urllib.parse.quote_plus(fn['thumb']),
            'catid': catid,                              # 键相同则覆盖，与 PHP 赋值一致
    }
    
    catid=int(request.args.get('id',0))
    db = get_db()
    rows = db.execute(
        "SELECT id, name, displayname, updatetime, thumb FROM radio_MMS_channel where catid=?",
        (str(catid),)
    ).fetchall()
    
    items=[build_item(fn, catid) for fn in rows]
    name=TypeList.get_type(catid)
    data={
        'code':0,
        'msg':f"{name}({catid})",
        'data':items
    }
    return jsonify(data)
    
#通过网络电台id获得播放清单
#http://api.qingting.fm/api/qinggan/qtradiov4/programs?id=<cid>&curpage=1&pagesize=10
@bp.route('/api/qinggan/qtradiov4/programs')
def radioMMS_Rrograms():
    cid=int(request.args.get('id',0))
    db = get_db()
    rows = db.execute(
        "SELECT id, name, updatetime, uid, catlog FROM radio_MMS_items where channelId=?",
        (str(cid),)
    ).fetchall()
    
    items = [
        {
        "id": str(16000 + int(rs["id"])),
        "name": rs["name"],
        "updatetime": rs["updatetime"],
        "mediainfo": {"download": f"/api/qinggan/radio/{rs['uid']}"},#必须是相对路径
            #app 将拼接成 http://od.qingting.fm + {download} 
        "type":f"{TypeList.get_type(rs['catlog'])}({rs['catlog']})"
        }
        for rs in rows
    ]
    
    data={
        'code':0,
        'msg':'',
        'data':items,
    }
    return jsonify(data)

#获得播放地址
# mediainfo.download
# http://od.qingting.fm/api/qinggan/radio/<uuid:uid>
@bp.route('/api/qinggan/radio/<uuid:uid>')
def play_mms(uid):
    print(uid)
    db = get_db()
    rs=db.execute(
        "SELECT url,name FROM radio_MMS_items where uid=?",
        (str(uid),)
    ).fetchone()
    
    if rs is not None:
        url=str(rs['url']).strip()
        if url:
            return redirect(url) #跳转流媒体m3u8地址
        else:
            return rs['name'],401
    
    return abort(404)