"""导航 / 地图周边服务。

包含两个高价值接口：
    经纬度返回城市名称： /getcityinfobyxy.php
    天气预报信息：       /gisnavi/tservice/gisnavi/weather/weatherInfo
"""

import time,math,requests,json
#from zoneinfo import ZoneInfo
from datetime import datetime
from bisect import bisect_left
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
from flask import Blueprint, Response, jsonify, request,current_app
import redis

#redis配置
GEO_KEY = 'lbs:geo:set';     # 存储坐标的 GEO 集合
RADIUS_KM = 5;               # 半径 5 公里
def getRedis():
    try:
        r=redis.Redis(
            host="127.0.0.1",
            port=6379,
            db=0,
            password=None,
            decode_responses=True, #设为True返回str
            )
        r.ping()
        return r
    except redis.ConnectionError:
        current_app.logger.error('Redis 连接失败')
        return None
    except Exception as e:
        current_app.logger.error('Redis 异常', e)
        return None

VERSION = "2.0 - 2.0.2142.1426" #app版本
#TZ = ZoneInfo("Asia/Shanghai") #时区

WMO_APP = {
    0: ("00", "晴"),
    1: ("01", "多云"),
    2: ("01", "多云"),
    3: ("02", "阴"),
    45: ("18", "雾"),
    48: ("18", "雾"),
    51: ("07", "小雨"),
    53: ("07", "小雨"),
    55: ("07", "小雨"),
    56: ("19", "冻雨"), #
    57: ("19", "冻雨"), #
    61: ("07", "小雨"), 
    63: ("08", "中雨"),
    65: ("09", "大雨"), #
    66: ("19", "冻雨"),
    67: ("19", "冻雨"),
    71: ("14", "小雪"),
    73: ("15", "中雪"), #
    75: ("16", "大雪"), #
    77: ("14", "小雪"),
    80: ("03", "阵雨"),
    81: ("03", "阵雨"),
    82: ("10", "暴雨"), #
    85: ("13", "阵雪"),
    86: ("13", "阵雪"),
    95: ("04", "雷阵雨"),
    96: ("05", "雷阵雨伴冰雹"), #
    99: ("05", "雷阵雨伴冰雹"), #
}
'''
代码 枚举名 	                     中文含义 
0	 CLEAR 	                        晴 
1	 CLOUDY 	                    多云 
2	 OVERCAST 	                    阴 
3	 SHOWERS 	                    阵雨 
4	 THUNDERYSHOWER 	            雷阵雨 
5  * THUNDERSTORMSACCOMPANIEDHAIL 	雷阵雨伴有冰雹 
6	 SLEET 	                        雨夹雪（雨雪天气） 
7	 DRIZZLE 	                    小雨 
8	 MODERATERAIN 	                中雨 
9  * HEAVYRAIN 	                    大雨 
10 * RAINSTORM 	                    暴雨 
11 * HEAVYRAINSTORM 	            大暴雨 
12 * SUPERRAINSTORM 	            特大暴雨 
13	 SNOWSHOWERS 	                阵雪 
14	 LIGHTSNOW 	                    小雪 
15 * MODERATESNOW 	                中雪 
16 * HEAVYSNOW 	                    大雪 
17 * SNOWSTORM 	                    暴雪 
18	 FOG 	                        雾 
19 * FREEZINGRAIN 	                冻雨 
20 * SANDSSTORM 	                沙尘暴 
21	 DRIZZLETOMODERATERAIN 	        小到中雨 
22	 MODERATETOHEAVYRAIN 	        中到大雨 
23 * HEAVYRAINTORAINSTORM 	        大到暴雨 
24 * RAINSTORMTOHEAVYRAINSTORM      暴雨到大暴雨 
25 * HEAVYTOSUPERRAINSTORM 	        大暴雨到特大暴雨 
26	 LIGHTTOMODERATESNOW 	        小到中雪 
27 * MODERATETOHEAVYSNOW 	        中到大雪 
28 * HEAVYSNOWTOSNOWSTORM 	        大到暴雪 
29	 DUST 	                        浮尘 
30	 SAND 	                        扬沙 
31 * HEAVYSANDSSTORM 	            强沙尘暴 
32 * WHIRLWIND 	                    浓雾 
33 * TORNADO 	                    龙卷风 
34	 WINDBLOWINGSNOW 	            弱高吹雪（吹雪） 
35	 LIGHTFOG 	                    轻雾 
53	 HAZE 	                        霾 
( *  恶劣天气判定 )
'''
DIRS = "北风 东北风 东风 东南风 南风 西南风 西风 西北风".split()
LIMITS = (1, 5, 11, 19, 28, 38, 49, 61, 74, 88, 102, 117)      # 蒲福风级
PM_BP = (0, 35, 75, 115, 150, 250, 350, 500)                   # PM2.5 浓度断点
PM_IAQI = (0, 50, 100, 150, 200, 300, 400, 500)
AQI_LEVELS = ("优", "良", "轻度污染", "中度污染", "重度污染", "严重污染")
#AQI_EMPTY = dict.fromkeys(("maincause", "no2", "so2", "co", "o31h", "o38h"), "")

def round_half_up(x):
    """等价于 JavaScript 的 Math.round：就近取整，.5 向正无穷方向进位"""
    return math.floor(x + 0.5)

def to_number(v):
    """等价于 JS 的 Number(v)：转换失败返回 NaN"""
    try:
        return float(v)
    except (TypeError, ValueError):
        return math.nan

def pick(arr, i):
    """安全取数组元素，越界或类型不符返回 None"""
    arr = arr if isinstance(arr, (list, tuple)) else []
    return arr[i] if 0 <= i < len(arr) else None

def num(v):                  # JS Math.round(Number(v) * 10) / 10
    n = to_number(v)
    return round_half_up(n * 10) / 10 if math.isfinite(n) else n
    
def fmt_num(v):
    """等价于 JS 的 String(Math.round(Number(v) * 10) / 10)"""
    #整数不带小数点，其余保留一位
    n = num(v)
    return "NaN" if not math.isfinite(n) else (str(int(n)) if n == int(n) else f"{n:.1f}")

def wmo_to_app(code):
    """WMO 天气代码 -> (Pateo 天气类型码, 中文描述)"""
    #return "05","雷阵雨伴有冰雹" 未来连续3天恶劣天气判定发送提示
    try:
        return WMO_APP.get(int(float(code))) or ("02", "阴")
    except (TypeError, ValueError):
        return "02", "阴"

def wind_dir(deg):
    """风向角度 -> 中文风向"""
    n = to_number(deg)
    return "" if not math.isfinite(n) else DIRS[round_half_up(n % 360 / 45) % 8]

def beaufort(kmh):
    """km/h -> 蒲福风级"""
    v = to_number(kmh)
    return "" if not math.isfinite(v) else f"{bisect_left(LIMITS, v)}级"

def fetch_json(url, timeout_ms=6000):
    """带超时的 GET + JSON 解析；HTTP 状态非 2xx 抛异常"""
    res = requests.get(url, timeout=timeout_ms / 1000.0)
    if not (200 <= res.status_code < 300):
        raise RuntimeError(f"HTTP {res.status_code} {url}")
    return res.json()

def geocode(city):           # 城市名 -> 坐标（Open-Meteo Geocoding）
    name = str(city).removesuffix("市")
    try:
        d = fetch_json("https://geocoding-api.open-meteo.com/v1/search?name="
                       + quote(name, safe="") + "&count=1&language=zh&format=json")
        hit = (d.get("results") or [None])[0]
        return hit and {"lat": hit["latitude"], "lon": hit["longitude"],
                        "name": hit.get("name") or name}
    except Exception:
        return None

def reverse_city(lat, lon):
    """坐标 -> 城市名（BigDataCloud 免费、无需 key）"""
    redis_cache=getRedis()

    if redis_cache:
        try:
            hits = redis_cache.geosearch(
                GEO_KEY, longitude=lon, latitude=lat,
                radius=RADIUS_KM, unit="km",
                sort="ASC", count=1, withdist=True,   # 显式取最近一条
            )
            if hits:
                member, dist = hits[0]
                current_app.logger.debug(f"GEO 命中 距离={dist * 1000:.0f}m [longitude={lon}, latitude={lat}]")
                return json.loads(member)
        except Exception as e:
            current_app.logger.error(f"GEO 查询失败: {e}")   # 查询失败不拦回源

    try:
        d = fetch_json(
            "https://api.bigdatacloud.net/data/reverse-geocode-client"
            f"?latitude={lat:g}&longitude={lon:g}&localityLanguage=zh"
        )
        r1 = d.get("city") or d.get("principalSubdivision") or ""
        r2 = d.get("locality") or ""
        
    except Exception as e:
        current_app.logger.error(f'坐标转城市:lat={lat:g},lon={lon:g} {e}')
        return ['','']
    
    if redis_cache and r1 and -85.05112878 < lat < 85.05112878:
        try:
            redis_cache.geoadd(GEO_KEY, (lon, lat, json.dumps([r1, r2], ensure_ascii=False)))
        except Exception as e:
            current_app.logger.error(f"GEO 回写失败: {e}")
    return [r1, r2]

def pm25_to_aqi(pm):
    """PM2.5 -> 中国 AQI"""
    v = to_number(pm)
    if not math.isfinite(v) or v < 0:
        return None
    if v >= 500:
        return 500
    i = max(1, bisect_left(PM_BP, v))
    lo, hi, a, b = PM_BP[i - 1], PM_BP[i], PM_IAQI[i - 1], PM_IAQI[i]
    return round_half_up(a + (v - lo) / (hi - lo) * (b - a))

def aqi_level(aqi):
    return "" if aqi is None else AQI_LEVELS[bisect_left((50, 100, 150, 200, 300), aqi)]

def build_aqis(lat, lon):
    #对齐app的空气质量aqi字段
    try:
        d = fetch_json(
            "https://air-quality-api.open-meteo.com/v1/air-quality"
            f"?latitude={lat:g}&longitude={lon:g}&current=pm2_5,pm10&timezone=Asia%2FShanghai",
            6000,
        )
        cur = d.get("current") or {}
        aqi = pm25_to_aqi(cur.get("pm2_5"))
        if aqi is None:
            return None
        level = aqi_level(aqi)
        return {
            "aqi": str(aqi),
            "pm25": str(int(cur.get("pm2_5"))), # >155判定pm2.5超标发送提示
            "pm10": fmt_num(cur.get("pm10")),
            "level": str(bisect_left((50, 100, 150, 200, 300), aqi)),
            "condition": level,
            "maincause": "",
            "no2": "",
            "so2": "",
            "co": "",
            "o31h": "",
            "o38h": "",
        }
    except Exception:
        return None

def build_days(fc):
    #对齐app天气预报接口
    daily = fc.get("daily") or {}
    current = fc.get("current") or {}
    #now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    days = []
    for i, date in enumerate(daily.get("time") or []):
        code, desc = wmo_to_app(pick(daily.get("weather_code"), i))
        max_t = pick(daily.get("temperature_2m_max"), i)
        min_t = pick(daily.get("temperature_2m_min"), i)
        wdir = wind_dir(pick(daily.get("wind_direction_10m_dominant"), i))
        power = beaufort(pick(daily.get("wind_speed_10m_max"), i))

        is_today = i == 0
        if is_today:
            cur_code, cur_desc = wmo_to_app(current.get("weather_code"))
            cur_temp = current.get("temperature_2m")
            cur_dir = wind_dir(current.get("wind_direction_10m"))
            cur_power = beaufort(current.get("wind_speed_10m"))
        else:
            cur_code, cur_desc = code, desc
            cur_temp = (to_number(max_t) + to_number(min_t)) / 2
            cur_dir, cur_power = wdir, power

        common = {
            "date": date,
            "publish_time": f"{date} 08:00:00",
            "last_update": now,
        }

        days.append({
            "item": [
                {
                    **common,
                    "daynight": "2",  # 当前
                    "temperature": fmt_num(cur_temp),
                    "weather_type": cur_code,
                    "weather_desc": cur_desc,
                    "wind_direction": cur_dir,
                    "wind_power": cur_power,
                },
                {
                    **common,
                    "daynight": "0",  # 白天
                    "max_temp": fmt_num(max_t),
                    "min_temp": fmt_num(min_t),
                    "weather_type": code,
                    "weather_desc": desc,
                    "wind_direction": wdir,
                    "wind_power": power,
                },
                {
                    **common,
                    "daynight": "1",  # 夜间
                    "max_temp": fmt_num(max_t),
                    "min_temp": fmt_num(min_t),
                    "weather_type": code,
                    "weather_desc": desc,
                    "wind_direction": wdir,
                    "wind_power": power,
                },
            ],
        })
    #days.append({'ds':fc.get('ds'),})
    return days

# 两个接口共用同一业务域，但 URL 前缀不统一，因此不设 url_prefix，rule 内写完整路径
bp = Blueprint('navi', __name__)


@bp.route('/getcityinfobyxy.php', methods=['GET'])
def get_city_info_by_xy():
    lon = to_number(request.args.get('longitude', ''))
    lat = to_number(request.args.get('latitude', ''))
    
    city=reverse_city(lat, lon)
    current_app.logger.info("getcityinfobyxy",city,f"lon={lon},lat={lat}")
    [c1,c2]=city
    
    xml_body = f'''<?xml version="1.0" encoding="UTF-8"?>
<response>
    <city>{c2}</city>
    <province>{c1}</province>
</response>'''
    return Response(xml_body, mimetype='application/xml')

#/gisnavi/tservice/gisnavi/weather/weatherInfo?latitude=31.23&longitude=121.47
#/gisnavi/tservice/gisnavi/weather/weatherInfo?city=上海
@bp.route('/gisnavi/tservice/gisnavi/weather/weatherInfo', methods=['GET', 'POST'])
def weather_info():
    if request.is_json:
        data = request.get_json()
        lat=data['latitude']
        lon=data['longitude']
    else:
        lat = request.values.get('latitude', None)
        lon = request.values.get('longitude', None)

    noCache=int(request.values.get('cache', 0))

    current_app.logger.info(f"weatherInfo : latitude={lat}, longitude={lon}")

    lat=to_number(lat)
    lon=to_number(lon)

    city = request.values.get('city', '').strip()
    
    redis_cache=getRedis()

    if (lat is None or lon is None) and city:
        #从城市名获得经纬度
        g = geocode(city)
        if g:
           lat= to_number(g['lat'])
           lon= to_number(g['lon'])
           city=g['name']
    else:
        #从经纬度获得城市名
        print(reverse_city(lat, lon))
        city= "".join(reverse_city(lat, lon))
    
    if lat is None or lon is None:
        #没有获取到经纬度
        return {
            "code": "3",
            "message": "GEO Params error.",
            "result": False,
            "timestamp": str(int(time.time())),
            "version": VERSION,
        }
    
    cache_weather_key = f"weather_{city}:{datetime.now().strftime('%Y%m%d')}"
    cache_Aqis_key = f"Aqis_{city}s:{datetime.now().strftime('%Y%m%d')}"
    fc=None
    aqis=None
    if redis_cache and noCache==0:
        fc=redis_cache.get(cache_weather_key)
        aqis=redis_cache.get(cache_Aqis_key)
    try:
        forecast_url = (
            f"https://api.open-meteo.com/v1/forecast?latitude={lat:g}&longitude={lon:g}"
            "&current=temperature_2m,weather_code,wind_speed_10m,wind_direction_10m"
            "&daily=weather_code,temperature_2m_max,temperature_2m_min,wind_speed_10m_max,wind_direction_10m_dominant"
            "&timezone=Asia%2FShanghai&forecast_days=4"
        )
        
        # 预报和空气质量并行；AQI 失败不影响主流程
        with ThreadPoolExecutor(max_workers=2) as pool:
            futs = {}
            if fc is None:
                futs["fc"] = pool.submit(fetch_json, forecast_url)
            else:
                fc=json.loads(fc)
                fc['ds']='cache'
            if aqis is None:
                futs["aq"] = pool.submit(build_aqis, lat, lon)
            else:
                aqis=json.loads(aqis)
                aqis['ds']='cache'

            if "fc" in futs:    
                fc = futs["fc"].result()
                redis_cache.setex(cache_weather_key,86400 * 2,json.dumps(fc))
                fc['ds']='open-meteo.com'
            if "aq" in futs:    
                aqis = futs["aq"].result()
                redis_cache.setex(cache_Aqis_key,86400 * 2,json.dumps(aqis))
                aqis['ds']='open-meteo.com'

        days = build_days(fc)
        
        out = {
            "code": "0",
            "message": "Successful",
            "result": True,
            "timestamp": str(int(time.time())),
            "version": VERSION,
            "city": city,
            "adcode": "",
            "weather": {
                "forecast": {"day": days},
                "livingindex": {"day": []},
                'ds':fc.get('ds')
            },
        }
        if aqis:
            out["aqis"] = aqis
        
        return jsonify(out)
        
    except Exception as e:
        return {
            "code": "500",
            "message": "upstream error: " + str(e),
            "result": False,
            "timestamp": str(int(time.time())),
            "version": VERSION,
        }
        
'''
    data = {
        'code': '0',          # 非0表示获取失败
        'message': 'Success',
        'result': 'true',
        'timestamp': int(time.time() * 1000),
        'version': '2.0 - 2.0.2142.1426',
        'city': city,
        'adcode': '',
        'weather': {
            'forecast': {
                'day': [
                    {'item': [
                        {
                            "date": "2026-12-15",
                            "publish_time": "2026-12-15 08:00:00",
                            "last_update": "2026-12-15 14:16:49",
                            "daynight": "2",          # 当前
                            "temperature": "6",
                            "weather_type": "07",
                            "weather_desc": "小雨",
                            "wind_direction": "北风",
                            "wind_power": "3级"
                        },
                        {
                            "date": "2026-12-15",
                            "publish_time": "2026-12-15 08:00:00",
                            "last_update": "2026-12-15 14:16:49",
                            "daynight": "0",          # 白天
                            "max_temp": "6.3",
                            "min_temp": "3.6",
                            "weather_type": "07",
                            "weather_desc": "小雨",
                            "wind_direction": "西北风",
                            "wind_power": "3级"
                        },
                        {
                            "date": "2026-12-15",
                            "publish_time": "2026-12-15 08:00:00",
                            "last_update": "2026-12-15 14:16:49",
                            "daynight": "1",          # 夜间
                            "max_temp": "6.3",
                            "min_temp": "3.6",
                            "weather_type": "07",
                            "weather_desc": "小雨",
                            "wind_direction": "西北风",
                            "wind_power": "3级"
                        }
                    ]},
                ]
            },
            'livingindex': {'day': []},
        },
        'aqis': {
            'aqi': '31',
            'pm25': '22',
            'pm10': '25.1',
            'level': '优',
            'condition': '优',
            'maincause': '',
            'no2': '',
            'so2': '',
            'co': '',
            'o31h': '',
            'o38h': '',
        }
    }
    return jsonify(data)
'''