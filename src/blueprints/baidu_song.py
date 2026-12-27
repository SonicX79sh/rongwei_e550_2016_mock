"""站点根路由。"""

from flask import Blueprint,request,jsonify,abort,redirect
from db import get_db
import random,time,re

MUSIC_HOST="http://openapi.baidu.com"

bp = Blueprint('baidu_song', __name__)

#返回指定歌手歌单
@bp.route('/rest/2.0/music/radio/songlist')
def radio_song_list():
    #keyword：搜索关键词，从 GET 参数 q 获取
    channelId  = request.args.get('channelid', '').strip()
    #page：页码，最小值为1
    page = max(1, int(request.args.get('page_no', 1)))
    #pagesize：每页条数，范围1~50，默认20
    pagesize = min(50, max(1, int(request.args.get('page_size', 20))))
    #计算分页
    offset = (page - 1) * pagesize
    
    if channelId:
        #查询频道元信息
        db=get_db()
        info=db.execute(
            "select artist, song_count, uid from radio_channel where channelid=?",
            (channelId,)
        ).fetchone()
        if info:
            #使用LIKE搜索适配多人合唱
            total = db.execute(
                "select COUNT(id) AS cnt from songs where artist LIKE ?",
                (f"%{info['artist']}%",)
            ).fetchone()[0]
            
            songsRows = db.execute(
                'select * from songs where artist LIKE ?  LIMIT ? OFFSET ?',
                (f"%{info['artist']}%",pagesize,offset,)
            ).fetchall()
            
            songList=[{
                'id'           : str(row['id']),
                'songid'       : row['uid'],
                'song_id'      : str(row['id']),
                'title'        : row['title'],
                'artist'       : row['artist'] if row['artist'] else '',
                'artist_name'  : row['artist'] if row['artist'] else '',
                'author'       : row['artist'] if row['artist'] else '',
                'album_title'  : row['album'] if row['album'] else '',
                'album_id'     : '0',
                'file_duration': str(round(int(row['duration']) / 1000)),
                'pic_small'    : f"{MUSIC_HOST}/cover/{row['uid']}?pic_small",
                'pic_big'      : f"{MUSIC_HOST}/cover/{row['uid']}?pic_big",
                "pic_s500"     : f"{MUSIC_HOST}/cover/{row['uid']}?pic_s500",
                'lrclink'      : f"{MUSIC_HOST}/lyric/{row['uid']}",
                'catlog'       : row['catlog'] if row['catlog'] else '',
                'bitrate'      : [{
                    'file_bitrate'   : re.search('\d+',row['bitrate']).group(),
                    'file_link'      : f"{MUSIC_HOST}/music/{row['uid']}", #必须是完整url
                    'file_extension' : row['extension'],
                    'file_size'      : str(row['filesize']),
                    'is_udition_url' : '0',
                    'preload'        : '0',
                    'show_link'      : '1',
                  }]
                }
                for row in songsRows
            ]
        
            random.shuffle(songList) #乱序    
        else:
            return {
                'error_code':-1,
                'error_msg':'channel not found',
                'result':{}
            }
    else:
       return {
                'error_code':-1,
                'error_msg':'channelid is required',
                'result':{}
        }     
    
    data={
        'error_code':50000,
        'error_msg':'',
        'id':channelId,
        'title':info['artist'],
        'create_time':int(time.time() * 1000),
        'song_count':str(total),
        'songlist':songList    
    }
    response = jsonify(data)
    response.content_type = 'application/json; charset=utf-8'
    return response          

#返回从songid关联推荐歌单
@bp.route('/rest/2.0/music/song/getRecommandSongList')
def song_recommand_list():
    songId=int(
        request.args.get('song_id',
            request.args.get('songid',
                request.args.get('id',0)
            )
        )
    )
    
    db=get_db()
    #第一步：查歌曲信息
    song=db.execute(
        "select * from songs where id=?",
        (songId,)
    ).fetchone()
    if song:
        #第二步：查同歌手其他歌曲 (默认20首)
        songsRows=db.execute(
            "select * from songs where artist LIKE ? and id <> ? order by seq asc limit ?",
            (f"%{song['artist']}%",songId,20)
        ).fetchall()
        #第三步:APP bug 数量太少会报错，需>=4
        if len(songsRows) < 4:
            songsRowsEx=db.execute(
                "select * from songs order by RANDOM() limit ?",
                (5,) #随意增加5首
            )
            #合并到主查询
            songsRows = list(songsRows) + list(songsRowsEx)
        
        songlist=[
            {
            'id'           : str(row['id']),
            'songid'       : row['uid'],
            'song_id'      : str(row['id']),
            'title'        : row['title'],
            'artist'       : row['artist'] if row['artist'] else '',
            'artist_name'  : row['artist'] if row['artist'] else '',
            'author'       : row['artist'] if row['artist'] else '',
            'album_title'  : row['album'] if row['album'] else '',
            'album_id'     : '0',
            'file_duration': str(round(int(row['duration']) / 1000)),
            'pic_small'    : f"{MUSIC_HOST}/cover/{row['uid']}?pic_small",
            'pic_big'      : f"{MUSIC_HOST}/cover/{row['uid']}?pic_big",
            "pic_s500"     : f"{MUSIC_HOST}/cover/{row['uid']}?pic_s500",
            'lrclink'      : f"{MUSIC_HOST}/lyric/{row['uid']}",
            'catlog'       : row['catlog'] if row['catlog'] else '',
            'bitrate'      : [{
                'file_bitrate'   : re.search('\d+',row['bitrate']).group(),
                'file_link'      : f"{MUSIC_HOST}/music/{row['uid']}", #必须是完整url
                'file_extension' : row['extension'],
                'file_size'      : str(row['filesize']),
                'is_udition_url' : '0',
                'preload'        : '0',
                'show_link'      : '1',
                }]
            }
            for row in songsRows    
        ]
        
    else:
        return {
            'error_code':-1,
            'error_msg':'song not found',
            'result':{}
        }
    
    data={
        'error_code':50000,
        'error_msg':'',
        'result':{
            'count':len(songlist),
            'list':songlist
        }
    }
    response = jsonify(data)
    response.content_type = 'application/json; charset=utf-8'
    return response
    
    

#返回场景歌单
@bp.route('/rest/2.0/music/song/getSmartSongList')
def song_smart_list():
    songId=int(
        request.args.get('scene_id',
            request.args.get('catalog_id',
                request.args.get('id',0)
            )
        )
    )
    #page：页码，最小值为1
    page = max(1, int(request.args.get('page_no', 1)))
    #pagesize：每页条数，范围1~50，默认10
    pagesize = min(50, max(1, int(request.args.get('page_size', 10))))
    #计算分页
    offset = (page - 1) * pagesize
    
    if songId:
        db=get_db()
        
        catalog=db.execute(
          "select * from radio_catalog where id=?",
          (songId,)
        ).fetchone()
        if catalog:
            #cid
            total=db.execute(
                "select COUNT(id) as cnt from songs where cid=?",
                (catalog['cid'],)
            ).fetchone()[0]
            songsRows=db.execute(
               "select * from songs where cid=? order by RANDOM() LIMIT ? OFFSET ?",
               (catalog['cid'],pagesize,offset)
            ).fetchall()
            
            songList=[
              {
                'id'           : str(row['id']),
                'songid'       : row['uid'],
                'song_id'      : str(row['id']),
                'title'        : row['title'],
                'artist'       : row['artist'] if row['artist'] else '',
                'artist_name'  : row['artist'] if row['artist'] else '',
                'author'       : row['artist'] if row['artist'] else '',
                'album_title'  : row['album'] if row['album'] else '',
                'album_id'     : '0',
                'file_duration': str(round(int(row['duration']) / 1000)),
                'pic_small'    : f"{MUSIC_HOST}/cover/{row['uid']}?pic_small",
                'pic_big'      : f"{MUSIC_HOST}/cover/{row['uid']}?pic_big",
                "pic_s500"     : f"{MUSIC_HOST}/cover/{row['uid']}?pic_s500",
                'lrclink'      : f"{MUSIC_HOST}/lyric/{row['uid']}",
                'catlog'       : row['catlog'] if row['catlog'] else '',
                'bitrate'      : [{
                    'file_bitrate'   : re.search('\d+',row['bitrate']).group(),
                    'file_link'      : f"{MUSIC_HOST}/music/{row['uid']}", #必须是完整url
                    'file_extension' : row['extension'],
                    'file_size'      : str(row['filesize']),
                    'is_udition_url' : '0',
                    'preload'        : '0',
                    'show_link'      : '1',
                    }]
              }
                for row in songsRows
            ]
            
        else:
            return {
                'error_code':-1,
                'error_msg':'catalog not found',
                'result':{}
            }
        
    else:
        return {
            'error_code':-1,
            'error_msg':'no songs',
            'result':{}
        }
    
    data={
       'error_code':50000,
       'error_msg':'',
       'id':catalog['cid'],
       'title':catalog['title'],
       'create_time':int(time.time() * 1000),
       'song_count':str(total),
       'songlist':songList
    }
    response = jsonify(data)
    response.content_type = 'application/json; charset=utf-8'
    return response          
