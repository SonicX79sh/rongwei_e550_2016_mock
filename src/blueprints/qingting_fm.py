"""站点根路由。"""

from flask import Blueprint,request,jsonify,abort,redirect
from db import get_db
from datetime import datetime, timedelta

bp = Blueprint('qingting_fm', __name__)

class Province:
    ProvinceId ={
        10: "上海",
        11: "北京",
        17: "江苏",
        18: "四川",
        19: "浙江",
        20:"湖南",
        21:"辽宁",
        22:"广东",
        23:"天津",
        24:"山西",
        25:"河南",
        26:"重庆",
        27:"湖北",
        28:"黑龙江",
        30:"河北",
        31:"山东",
        32:"安徽",
        33:"甘肃",
        34:"福建",
        36:"广西",
        37:"贵州",
        38:"江西",
        39:"吉林",
        40:"宁夏",
        41:"青海",
        42:"西藏",
        43:"海南",
        44:"内蒙古",
        45:"新疆",
        46:"云南",
        47:"香港",
        48:"澳门",
        49:"台湾",
        51:"陕西",
    }
    @classmethod
    def get_province(self, pid):
        return self.ProvinceId.get(pid,'未知')

class TypeList:
    typeId={
        9:"国内台",
        54:'音乐',
        55:"体育",
        57:"交通",
        67:"新闻",
        68:"综合",
        69:"曲艺",
        70:"生活",
        71:"经济",
        72:"文艺",
        73:"都市",
        74:"旅游",
        75:"方言",
        76:"外语",
        86:"iRadio",
        96:"国外台",
        285:"百事通",
        100003:"本地台",

    }
    @classmethod
    def get_type(self, pid):
        return self.typeId.get(pid,'未知')

#本地电台频率名称对照清单 app将在获得gps定位后根据城市id查询fm电台
# http://api.qingting.fm/api/qinggan/qtradiov2/items?id=<provinceId>&curpage=1&pagesize=256
@bp.route('/api/qinggan/qtradiov2/items',methods=['GET'])
def radioFM_Items():
    id=int(request.args.get('id', 0)) #城市id
    db = get_db()
    rows = db.execute(
        "SELECT id, name, frequency, typeid FROM radio_FM_Items where provinceId=? order by frequency",
        (str(id),)
    ).fetchall()
    items = [
        {
            'id':row['id'],
            'name':row['name'],
            'frequency':row['frequency'],
            'typeid':row['typeid'],
            'desc':TypeList.get_type(row['typeid'])
        }
        for row in rows
    ]

    name=Province.get_province(id)
    data={
        'code':0,
        'msg':f"{name}({id})",
        'data':items,
    }
    return jsonify(data)

#本地电台网络回放表    
#http://api.qingting.fm/api/qinggan/qtradiov2/liveprograms?id=<id>&day=<yesterday,today>
@bp.route('/api/qinggan/qtradiov2/liveprograms')
def liveprograms():
    def calculate_seconds_diff(start_time_str, end_time_str):
        """
        计算两个时间字符串之间的秒数差
        参数格式: "H:M" 或 "HH:MM"
        """
        def to_seconds(t):
            h, m = map(int, t.split(':'))
            return h * 3600 + m * 60

        start_sec = to_seconds(start_time_str)
        end_sec = to_seconds(end_time_str)

        diff = end_sec - start_sec
        # 如果差值为负，说明跨天了，加上一天的秒数
        if diff < 0:
            diff += 24 * 3600
    
        return diff
    
    day = ['回放', '周日', '周一', '周二', '周三', '周四', '周五', '周六']

    id=int(request.args.get('id', 0))
    
    try:
        days=request.args.get('day', '').split(',') #app返回'1,2'
    except:
        days=['0']
    
    db = get_db()
    rs = db.execute(
        "SELECT name, frequency,typeid  FROM radio_FM_Items where id=?",
        (str(id),)
    ).fetchone()

    programs_1={}
    #programs_2={}
    if rs is not None:
        programs_1={
            'channelId':str(id),
            'radioName':rs['name'],
            'frequency':rs['frequency'],
            'name':'网络直播', #day[int(days[0])], #昨天
            'broadcasttime':"00:00",
            'duration':str(86400)  #24小时
        }
        
        #当天的节目表
        week = (datetime.now().weekday() + 1) % 7 + 1 #对齐app中对于星期几的取值
        #按日查询
        items=db.execute(
            "SELECT * FROM radio_FM_Programs where id=? and week=? order by startTime", 
            (id, week)
        ).fetchall() 

        if(len(items)==0): 
            #按分组查询
            items=db.execute(
                "SELECT * FROM radio_FM_Programs where week=0 and id=? and weekDay LIKE ? order by startTime", 
                (id, f"%{day[int(days[1])]}%")
            ).fetchall()

        today_programs=[    
            {
                'channelId':str(id),
                'radioName':rs['name'],
                'frequency':rs['frequency'],
                'name':it['name'],
                'broadcasttime':it['startTime'],
                'duration':str(calculate_seconds_diff(it['startTime'],it['endTime'])),
            }
            for it in items
        ]
        
        '''
        {
            'channelId':str(id),
            'radioName':rs['name'],
            'frequency':rs['frequency'],
            'name':day[int(days[1])], #当天
            'broadcasttime':"00:00",
            'duration':str(86400)  #24小时
        }
        '''
    name=TypeList.get_type(rs['typeid'])
    data={
      'data':{
        'code':0,
        'msg':f"{name}({rs['typeid']})",
        'mediainfo':{
            'id':id
        },
        'programs':[
            { 'programs' : [ programs_1 ] },
            { 'programs' : today_programs },
        ],
      }
    }
    return jsonify(data)

#本地电台网络回放地址响应
#http://hls.qd.qingting.fm/cache?id=<id>&start=<time>&end=<time>
@bp.route('/cache')
def RadioNetCache():
    id=int(request.args.get('id', 0))
    '''
    省略时间段判断
    '''
    db = get_db()
    rs = db.execute(
        "SELECT name, url FROM radio_FM_Items where id=?",
        (str(id),)
    ).fetchone()
    if rs is not None:
        url=str(rs['url']).strip() #
        if url:
            return redirect(url) #跳转流媒体m3u8地址
        else:
            return rs['name'],401
    
    return abort(404)
