"""站点根路由。"""

from flask import Blueprint,request,jsonify,current_app
from db import get_db
import random,re

bp = Blueprint('baidu_search', __name__)

MUSIC_HOST="http://openapi.baidu.com"

#歌曲信息 歌曲封面图片搜索
@bp.route('/rest/2.0/music/search/lrcpic')
def search_lrcpic():
    #query传参格式为：<歌曲名>$$<歌手名>
    query=request.args.get('query','').strip()
    if(query):
        #解析 query
        parts=query.split('$$')
        titlePart=parts[0].strip()
        artistPart=parts[1].strip()
        current_app.logger.info(f"search_lrcpic => {titlePart} , {artistPart}")
        #尝试从 DB 查找匹配的歌曲
        db=get_db()
        likeKey1=f"%{titlePart}%"
        likeKey2=f"%{artistPart}%"
        
        rs=db.execute(
            "select * from songs where title LIKE ? and artist LIKE ?",
            (likeKey1,likeKey2,)
        ).fetchone()
        
        if(rs):
            #dummyPic=f"{MUSIC_HOST}/cover/{rs['uid']}"
            songInfo={'songinfo':[{
                'song_id'     : str(rs['id']),
                'title'       : rs['title'],
                'author'      : rs['artist'],
                'lrclink'     : f"{MUSIC_HOST}/lyric/{rs['uid']}",
                'album_id'    : 0, #专辑id
                'artist_id'   : 0, #歌手id
                'pic_s1000'   : f"{MUSIC_HOST}/cover/{rs['uid']}?pic_s1000",
                'pic_s500'    : f"{MUSIC_HOST}/cover/{rs['uid']}?pic_s500",
                'pic_s180'    : f"{MUSIC_HOST}/cover/{rs['uid']}?pic_s180",
                'avatar_s500' : f"{MUSIC_HOST}/cover/{rs['uid']}?avatar_s500",
                'avatar_s180' : f"{MUSIC_HOST}/cover/{rs['uid']}?avatar_s180",
            }]
            }
        else:
            return {
                'error_code':-1,
                'error_msg':'not find',
                'result':{}
            }
    else:
        return {
            'error_code':-1,
            'error_msg':'not query',
            'result':{}
        }
    
    data={
        'error_code':50000,
        'error_msg':'',
        'result':songInfo
    }
    
    response = jsonify(data)
    response.content_type = 'application/json; charset=utf-8'
    return response          
        
    
#搜索歌曲 根据关键词（q）模糊匹配 title/artist/album，支持分页返回
@bp.route('/rest/2.0/music/search')
@bp.route('/rest/2.0/music/search/scene')
def search_songs():
    #keyword：搜索关键词，从 GET 参数 q 获取
    keyword  = request.args.get('q', request.args.get('raw_text','')).strip()
    #page：页码，最小值为1
    page = max(1, int(request.args.get('page_no', 1)))
    #pagesize：每页条数，范围1~50，默认10
    pagesize = min(50, max(1, int(request.args.get('page_size', 10))))
    #计算分页
    offset = (page - 1) * pagesize
    
    current_app.logger.info(f"search_songs => {keyword} , page = {page}/{offset}/{pagesize}")
    
    if keyword:
        db=get_db()
        likeKey = f"%{keyword}%"
        
        songsRows=db.execute(
            "select * from songs where title LIKE ? OR artist LIKE ? OR album LIKE ? OR catlog LIKE ? order by seq desc LIMIT ? OFFSET ?",
            (likeKey,likeKey,likeKey,likeKey,pagesize,offset)
        ).fetchall()
        
        if len(songsRows)==0:
            return {
                'error_code':-1,
                'error_msg':'no songs',
                'result':{}
            }
        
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
        
        random.shuffle(songList) #乱序
        
    else:
        return {
            'error_code':-1,
            'error_msg':'q is required',
            'result':{}
        }

    data={
        'error_code':50000,
        'error_msg':'',
        'result':{
            'scene_info':{
                'scene_list':[{
                    'scene_id':'0',
                    'scene_name':songList[0]['artist'],
                    'icon_android':'',
                }],
            'song_list':songList    
            },
        }
    }
    
    response = jsonify(data)
    response.content_type = 'application/json; charset=utf-8'
    return response          

#放前获取歌曲详情+播放地址
@bp.route('/rest/2.0/music/song/getInfos')
def song_get_infos():
    songId=int(request.args.get('songid', request.args.get('song_id', 0)))
        
    db=get_db()
    row=db.execute(
        "select * from songs where id=?",
        (songId,)
    ).fetchone()
        
    if row:
        current_app.logger.info(f"song_get_infos : {row['artist']} - {row['title']}")
        songInfo={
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
        }
        bitrate=[{
            'file_bitrate'   : re.search('\d+',row['bitrate']).group(),
            'file_link'      : f"{MUSIC_HOST}/music/{row['uid']}", #必须是完整url
            'file_extension' : row['extension'],
            'file_size'      : str(row['filesize']),
            'is_udition_url' : '0',
            'preload'        : '0',
            'show_link'      : '1',
        }]

        cursor = db.execute("update songs set seq=seq+1 where id=?",(row['id'],))
        db.commit()
        if cursor.rowcount == 0:
            current_app.logger.warning('song_get_infos : song seq update fail')
    else:
        return {
            'error_code':-1,
            'error_msg':'song not found',
            'result':{}
        }
        
    data={
        'error_code':50000,
        'error_msg':'',
        'songinfo':songInfo,
        'bitrate':bitrate
    }
    
    response = jsonify(data)
    response.content_type = 'application/json; charset=utf-8'
    return response          
        
    
