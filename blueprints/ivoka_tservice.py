import time

from flask import Blueprint, jsonify,current_app,request
from db import get_db
#from dateutil import parser
import datetime

bp = Blueprint('tas', __name__,)

#https://2civireg.ivoka.com.cn
#https://tsp.ivoka.com.cn
#/data/data/<com.pateo.tsp>/databases/remoteconfig.db ？

"""保险信息接口（仅提示）

原路径：
    https://tsp.ivoka.com.cn/tas/tservice/cc/getCarInsuranceDetail
    https://tsp.ivoka.com.cn/tas/tservice/cc/getCarInsuranceDetail/<data>

    未过期且剩余天数 ≤ 40 天
    且该月尚未提醒过（MonthFilter）
    check_login用户已登录（开发后门  /tmp/fake_login 文件存在）
    该接口实际无作用
"""
@bp.route('/tas/tservice/cc/getCarInsuranceDetail')
@bp.route('/tas/tservice/cc/getCarInsuranceDetail/<pdsn>')
def get_car_insurance_detail(pdsn=''):
    current_app.logger.info(f"[{request.method}]{request.url}")
    data = {
        'ResultVo': {
            'status': {
                'code': 0,
                'description': 'ok',
            },
            'carInsuranceDetailVo': {
                'carInsuranceDetail': {
                    'carId': 1,
                    'createTime': time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
                    'id': 'insurance-01',
                    'insuranceEndTime': '2026-12-31 23:59:59',
                    'insurancePeopleTotal': 5,
                    'insuranceProfileId': 'profile-001'
                },
                'insuranceProfile': {
                    'descript': 'xx车险',
                    'id': 'profile-001'
                },
                'vhlProfile': {
                    "vin": "LFV2A21S1C0000001",           # 车架号
                    "pdsn": f"{pdsn}",                   # 平台数据服务号（Platform Data Service Number），车机端唯一车辆 ID
                    "vhlLisence": "沪A12345",              # 车牌号
                    "vhlBrandId": "0",                    # 车辆品牌字典 ID
                    "vhlSeriesId": "0",                   # 车系字典 ID
                    "vhlTypeId": "0",                     # 车型字典 ID
                    "vhlColorId": "0",                    # 车身颜色字典 ID
                    "vhlUserId": "",
                    "driverCode": "123456",               # 驾驶员编码
                    "driverDate": "2016-01-01",           # 驾驶员生效日期
                    "dueDate": "",                        # 下次保养到期日 / 保险到期日
                    "synNum": "0",                        # 同步批次号（TSP 服务端与车机端数据同步时用的单调递增序号，避免重复/乱序）
                    "accountType": "",                    # 账户类型（车主/租户/企业）
                    "assType": "混动",                    # 变速箱类型（手动/自动/CVT/双离合，Auto Transmission 类型）
                    "brandName": "荣威",                  # 品牌
                    "color": "白",                        # 车身颜色描述
                    "createTime": "2016-05-01",           # 注册时间
                    "customerId": "",                     # 客户 ID（车主侧）
                    "dealerId": "",
                    "dealerName": "",
                    "doptCode": "",
                    "lcdv": "",
                    "licensePlateColor": "蓝",            # 车牌颜色
                    "seriesName": "E550",
                    "typeName": "轿车",                   # 车型名
                    "serviceLevelId": "5",                # 服务等级
                    "pin": "",
                    # "mileage": 12000,                   # 当前里程（km）
                    # "vhlStatus": "0",                   # 车辆状态码（在用/停用/报废等，字典值）
                    # "newbieDate": "2016-05-01",         # 新车交付日期
                    # "recordStatus": "0",                # 记录状态（车辆档案在 TSP 端的同步/校验状态）
                    # "emissions": "国六",                # 排放标准（国五/国六等）
                    # "insuranceId": "",                  # 当前生效保险单 ID
                    # "insuranceNo": "",                  # 保险单号（承保公司编码）
                    # "insurancePhone": "400123456",      # 保险公司客服电话
                    # "istest": 0,                        # 是否测试车辆：0=正式车，1=测试车
                    # "lastMaintenanceDate": "2026-12-09T21:58:10+08:00",  # 上次保养日期(注意日期格式)
                    # "lcdv": "",                         # Last Change Detection Value（最后变更检测值，乐观锁/增量同步用）
                }
            }
        },
    }
    response = jsonify(data)
    response.content_type = 'application/json; charset=utf-8'
    return response    

"""ivoka 基础功能接口 —— 节假日信息。
原路径：/usi/tservice/usi/calendar/query/holidays/<int:year>
type
枚举	                    值	    含义
NewYearsDay	                101     元旦
SpringFestival	            201	    春节
ValentinesDay	            214	    情人节
LanternFestival	            215	    元宵节
Carnival	                220	    狂欢节
InternationalWomensDay	    318     妇女节
FoolsDay	                401	    愚人节
Easter	                    404     复活节
InternationalLabourDay	    501	    劳动节
MothersDay	                510	    母亲节
InternaltionalChildrensDay  601     儿童节
FathersDay	                620     父亲节
DragonBoatFestival          505     端午节
DoubleSeventhDay            707     七夕
MoonFestival                915     中秋节
TeachersDay                 910     教师节
DoubleNinthFestival         909     重阳节
NationalDay                 1001    国庆节
Halloween	                1031    万圣节
ThanksGiving        	    1125    感恩节
NruseDay                    1212    护士节
Christmas                   1225    圣诞节
UNKNOWN	                    9999    (未知兜底)
"""
@bp.route('/usi/tservice/usi/calendar/query/holidays/<int:year>')
def holidays(year):
    current_app.logger.info(f"[{request.method}]{request.url}")
    def format_date_smart(date_str: str, end=False) -> str:
        #dt_obj = #parser.parse(date_str)
        target_date = datetime.date.fromisoformat(date_str)
        #target_date = dt_obj.date()
        if end:
            end_of_day = datetime.datetime.combine(target_date, datetime.time.max)
            return end_of_day.strftime('%Y-%m-%d %H:%M:%S')
        else:
            start_of_day = datetime.datetime.combine(target_date, datetime.time.min)
            return start_of_day.strftime('%Y-%m-%d %H:%M:%S')
    
    db = get_db()
    rows = db.execute(
        "SELECT key,content,start,end,type,imgUrl FROM holidays where strftime('%Y', start)=?",
        (str(year),)
    ).fetchall()
    list = [
        {
            "key": row['key'],
            "content": row['content'],
            "start": format_date_smart(row['start']),
            "end": format_date_smart(row['start'],True),
            "type": "9999",
            "imgUrl": ""
        }
        for row in rows
    ]
    '''
    list.append({
        "key":'test',
        "content":"测试的节日",
        "start":format_date_smart('2026-12-22'),
        "end": format_date_smart('2026-12-31',True),
        "type":"1212",
        "imgUrl": ""
    })
    '''
    data = {
        'Response': {
            'code': 0,
            'result': 'true',
            'message': 'ok',
            'timestamp': int(time.time() * 1000),
            'contentList': list,
        }
    }
    response = jsonify(data)
    response.content_type = 'application/json; charset=utf-8'
    return response    

"""软件版本上报接口。
原路径：
    /vms/tservice/vms/updateSoftwareReference/<data>/<version>
    /vms/tservice/vms/updateSoftwareReference/<data>/<version>/<type>
"""
@bp.route('/vms/tservice/vms/updateSoftwareReference/<data>/<version>')
@bp.route('/vms/tservice/vms/updateSoftwareReference/<data>/<version>/<type>')
def software_reference(data, version, type=''):
    current_app.logger.info(f"[{request.method}]{request.url}")
    data = {
        'Response': {
            'status': {
                'code': 0,
                'decription': 'success',
            },
        }
    }
    return jsonify(data)

#https://2civireg.ivoka.com.cn/portal/checkLogin
#https://tsp.ivoka.com.cn/portal/checkLogin
@bp.route('/portal/checkLogin')
def check_login():
    current_app.logger.info(f"[{request.method}]{request.url}")
    q=request.values()
    print(q)
    data = {
        "CheckVo":{
            "Status ":{
                "code":0,
                'decription': 'success',
            }
        },
        "VhlUser":{
            "id":'001',
        }
    }
    return jsonify(data)