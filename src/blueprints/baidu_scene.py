"""站点根路由。"""

from flask import Blueprint,jsonify
from db import get_db
from functools import cmp_to_key
import urllib.parse

bp = Blueprint('baidu_scene', __name__)

MUSIC_HOST = "http://openapi.baidu.com"

#按场景分类
@bp.route('/rest/2.0/music/scene/getSceneToDevice')
def sceneGetDevice():

    db=get_db()

    cats = db.execute(
        'select * from radio_catalog where status=? order by sort_order asc', 
        (1,)
    ).fetchall()
    
    items = [
        {
            'scene_id':str(rs['id']),
            'scene_name':rs['title'],
            'icon_android':MUSIC_HOST + rs['thumb'],
        }
        for rs in cats
    ]

    scenes = []
    for rs in items:
        scenes.append(int(rs['scene_id']))
    scenes.reverse() #反序
    scenes.insert(0,scenes.pop()) #将最后一个元素移到开头

    data={
        'error_code':50000,
        'error_msg':'',
        'result':{
            'scene_period':{
                "action":{
                    "result":scenes
                },
                "emotion":{
                    "result":[1]
                },
                "operation":{
                    "result":[1]
                },
                "other":{ 
                    "result":[1]
                }
            },
            'scene_info':items
        }
    }

    response = jsonify(data)
    response.content_type = 'application/json; charset=utf-8'
    return response          

#按歌手分类
@bp.route('/rest/2.0/music/radio/catalog')
def radioCatalog():
    def channels_sort(a,b):
        return 1 if a["song_count"] < b["song_count"] else -1

    db=get_db()

    #随机返回收录3首歌曲以上的60位歌手
    rs = db.execute(
        "select * from radio_channel where song_count >= ? order by RANDOM() limit ?",
        (3,60)
    ).fetchall()
    rs.sort(key=cmp_to_key(channels_sort)) #按收录歌曲数量排序
    channels = [dict(r) for r in rs]
    items=[]
    for rs in channels:
        thumb=f"{MUSIC_HOST}/artists/{urllib.parse.quote_plus(rs['artist'])}.jpg"
        items.append({
            'channelinfo':{
                'name'     :rs['artist'],
                'artistid' :rs['uid'],
                'thumb'    :(rs.get('thumb') or thumb) + '?thumb',
                'avatar'   :(rs.get('thumb') or thumb) + '?avatar',
                'count'    :str(rs['song_count']),
                'channelid':rs['channelid'],
            }
        })
    
    catalogs=[
        {
            'title'       : '歌手',
            'cid'         : 'ch_001',
            'channellist' : items,
        }
    ]

    data={
        'error_code':50000,
        'error_msg':'',
        'catalog':catalogs
    }

    response = jsonify(data)
    response.content_type = 'application/json; charset=utf-8'
    return response          


    

