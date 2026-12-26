"""站点根路由。"""

from flask import Blueprint,request,jsonify,current_app,send_file
from db import get_db
from pathlib import Path
import os
import urllib.parse

bp = Blueprint('baidu_radio', __name__)

MISIC_ROOT_PATH=Path(__file__).resolve().parents[1] / 'mp3'

MIME_MAP = {
    "mp3": "audio/mpeg",
    "flac": "audio/flac",
    "wav": "audio/wav",
    "aac": "audio/aac",
}

#歌曲
@bp.route('/music/<uuid:uid>')
def play_music_stream(uid):
    db=get_db()
    info=db.execute(
        "select id, extension, filename from songs where uid=?",
        (str(uid),)
    ).fetchone()
    if info:
        music_path = MISIC_ROOT_PATH / info['filename'].lstrip("/")
        if not music_path.is_file():
            return "file not found",404
        
        filename=os.path.basename(info['filename'])
        
        resp = send_file(
            music_path,
            mimetype=MIME_MAP.get(
                music_path.suffix.lstrip(".").lower(),
                "application/octet-stream"
            ),
            conditional=True,        # 自动处理 Range，返回 206 / 416
            download_name=urllib.parse.quote_plus(filename),
        )
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Expose-Headers"] = (
            "Content-Range, Content-Length, Accept-Ranges"
        )
        #resp.headers["Content-Disposition"] = (
        #    f"inline; filename={urllib.parse.quote_plus(filename)}"
        #)

        return resp
    else:
        return "song not found",404
    
#歌词
@bp.route('/lyric/<uuid:uid>')
def get_music_lyric(uid):
    db=get_db()
    info=db.execute(
        "select id, extension, filename from songs where uid=?",
        (str(uid),)
    ).fetchone()
    if info:
        music_path = MISIC_ROOT_PATH / info['filename'].lstrip("/")
        lrc_path=music_path.with_suffix(".lrc")
        print(lrc_path)
        if not lrc_path.is_file():
            return "file not found",404
        
        filename=os.path.basename(lrc_path)
        
        resp = send_file(
            lrc_path,
            mimetype="text/plan; charset=utf-8",
            #conditional=True,        # 自动处理 Range，返回 206 / 416
            download_name=urllib.parse.quote_plus(filename),
        )
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Expose-Headers"] = (
            "Content-Range, Content-Length, Accept-Ranges"
        )
        
        return resp
    else:
        return "song not found",404
#封面
@bp.route('/cover/<uuid:uid>')
def get_music_cover(uid):
    db=get_db()
    info=db.execute(
        "select id, extension, filename from songs where uid=?",
        (str(uid),)
    ).fetchone()
    if info:
        music_path = MISIC_ROOT_PATH / info['filename'].lstrip("/")
        lrc_path=music_path.with_suffix(".jpg")
        print(lrc_path)
        if not lrc_path.is_file():
            return "file not found",404
        
        filename=os.path.basename(lrc_path)
        
        resp = send_file(
            lrc_path,
            mimetype="image/jpeg",
            #conditional=True,        # 自动处理 Range，返回 206 / 416
            download_name=urllib.parse.quote_plus(filename),
        )
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Expose-Headers"] = (
            "Content-Range, Content-Length, Accept-Ranges"
        )
        
        return resp
    else:
        return "song not found",404    
#歌手
@bp.route('/artists/<filename>')
def get_artists_cover(filename):
    artists_path= Path(current_app.static_folder) / f"artists/{filename}"
    if artists_path.is_file():
        filename=os.path.basename(filename)
        resp = send_file(
            artists_path,
            mimetype="image/jpeg",
            #conditional=True,        # 自动处理 Range，返回 206 / 416
            download_name=urllib.parse.quote_plus(filename),
        )
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Expose-Headers"] = (
            "Content-Range, Content-Length, Accept-Ranges"
        )
        
        return resp
    else:
        return "file not found",404    
#图标
@bp.route('/thumb/<filename>')
def get_thumb(filename):
    thumb_path=Path(current_app.static_folder) / f"thumb/{filename}"
    if thumb_path.is_file():
        filename=os.path.basename(filename)
        resp = send_file(
            thumb_path,
            mimetype="image/*",
            #conditional=True,        # 自动处理 Range，返回 206 / 416
            download_name=urllib.parse.quote_plus(filename),
        )
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Expose-Headers"] = (
            "Content-Range, Content-Length, Accept-Ranges"
        )
        
        return resp
    else:
        return "file not found",404    
