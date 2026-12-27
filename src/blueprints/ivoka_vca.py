"""车辆信息上报（高价值）。

原路径：POST /vca/vhlReceiveGateway
"""

from flask import Blueprint, request,current_app, jsonify
from datetime import datetime
import os,json
from uuid import uuid4
from pathlib import Path

bp = Blueprint('vca', __name__, )

BASE_DIR = Path(__file__).resolve().parents[1]
BASE_RUNTIME_PATH = BASE_DIR / 'runtime'

def hex_to_gps(hex_string: str):
    if len(hex_string) != 16:
        return False
    lon_hex = hex_string[0:8]
    lat_hex = hex_string[8:16]
    lon_int = int(lon_hex, 16)
    lat_int = int(lat_hex, 16)
    return {
        'longitude': lon_int / 1000000.0,
        'latitude': lat_int / 1000000.0
    }

def decode_packed_time(hexstr: str) -> str:
    v = int.from_bytes(bytes.fromhex(hexstr.replace(" ", "")), "big")
    year  = (v >> 26) & 0x3F      # 6 位
    month = (v >> 22) & 0x0F      # 4 位
    day   = (v >> 17) & 0x1F      # 5 位
    hour  = (v >> 12) & 0x1F      # 5 位
    mi    = (v >> 6)  & 0x3F      # 6 位
    sec   =  v        & 0x3F      # 6 位
    return f"20{year:02d}-{month:02d}-{day:02d} {hour:02d}:{mi:02d}:{sec:02d}"

def get_sub_receive_gateway(val_bytes: bytes):
    blocks = val_bytes.split(b'\x7D')
    items = {}
    for bs in blocks:
        if bs == b'':
            continue
        its = bs.split(b'\x7C')
        its_s = {}
        for fn in its:
            if fn == b'':
                continue
            field_id = fn[0]
            field_val = fn[1:]
            if field_val == b'':
                continue

            if field_id == 0x01:
                #ts = int(field_val.hex(), 16)
                its_s[f"{field_id:02X}"] = {
                    'val':decode_packed_time(field_val.hex()), #datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S'),
                    'key':'time',
                    'desc':'时间'
                }
            elif field_id == 0x05:
                its_s[f"{field_id:02X}"] = {
                    'val':hex_to_gps(field_val.hex()),
                    'key':'Coordinates',
                    'desc':'经纬度',
                }
            elif field_id == 0x08:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'key':'TotalMileage',
                    'desc':'总里程'
                }
            elif field_id == 0x09:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'剩余里程',
                    'key':'RemainMileage'
                }
            elif field_id == 0x0A:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'保养前里程',
                    'key':'MileageBeforeMaintenance'
                }
            elif field_id == 0x0B:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'水温',
                    'key':'TemperatureEngineWater',
                }
            elif field_id == 0x0C:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'油温',
                    'key':'TemperatureEngineOil'
                }
            elif field_id == 0x0D:
                its_s[f"{field_id:02X}"] = {
                    'val':f"{int(field_val.hex(), 16)}%",
                    'desc':'机油液位',
                    'key':'EngineOilLevel'
                }
            elif field_id == 0x0E:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'油量',
                    'key':'FuelLevel',
                }
            elif field_id == 0x0F:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'累计油耗',
                    'key':'TotalVolumeFuelConsumed',
                }
            elif field_id == 0x10:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()}",
                    'desc':'告警',
                    'key':'JDAAlerts',
                }
            elif field_id == 0x11:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()}",
                    'desc':'车辆状态',
                    'key':'VehicleState',
                }
            elif field_id == 0x12:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()}",
                    'desc':'发动机状态',
                    'key':'EngineState',
                }
            elif field_id == 0x13:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()}",
                    'desc':'在用网络',
                    'key':'NetworkInUse',
                }
            elif field_id == 0x1b:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'单次里程',
                    'key':'EachMileage',
                }
            elif field_id == 0x1c:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'单次油耗',
                    'key':'EachVolumeFuelConsumed',
                }
            elif field_id == 0x1D:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'卫星数',
                    'key':'SatelliteNumber',
                }
            elif field_id == 0x1e:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()}",
                    'desc':'备用电池',
                    'key':'BackupBattery',
                }
            elif field_id == 0x1F:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'距保养天数',
                    'key':'DaysBeforeMaintenance',
                }
            elif field_id == 0x20:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()[:2]}, {int(field_val.hex()[-2:], 16)}", #固定取末两位,
                    'desc':'车速',
                    'key':'CurrentSpeed',
                }
            elif field_id == 0x21:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()}",
                    'desc':'加速',
                    'key':'Acceleration',
                }
            elif field_id == 0x22:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()}",
                    'desc':'减速',
                    'key':'Deceleration',
                }
            elif field_id == 0x23:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()}",
                    'desc':'激烈驾驶',
                    'key':'IntenseDriving',
                }
            elif field_id == 0x24:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'航向',
                    'key':'Heading',
                }
            elif field_id == 0x25:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()}",
                    'desc':'点火',
                    'key':'Ignition',
                }
            elif field_id == 0x26:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()}",
                    'desc':'熄火',
                    'key':'Flameout',
                }
            elif field_id == 0x29:
                t_status= field_val.hex()[:2]
                t_part = field_val[1:]
                its_s[f"{field_id:02X}"] = {
                    'val': f"0x{t_status}, {decode_packed_time(t_part.hex())}",
                    'desc':'GPS状态',
                    'key':'GpsStatus',
                }
                #try:
                #    its_s['GPS时间(GpsStatus)'] = decode_packed_time(t_part.hex()) #datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
                #except:
                #    its_s['GPS时间(GpsStatus)'] =''
            elif field_id == 0x3A:
                its_s[f"{field_id:02X}"] = {
                    'val':int(field_val.hex(), 16),
                    'desc':'转速',
                    'key':'EngineSpeed',
                }
            else:
                its_s[f"{field_id:02X}"] = {
                    'val':f"0x{field_val.hex()}",
                }

            if not its_s:
                continue

        first_byte = bs[0]
        if first_byte == 0x01:
            items.update(its_s)
            #items['time']=its_s
        elif first_byte == 0x02:
            items['DetailInfo'] = its_s
    return items

def get_receive_gateway(data):
    fields = data.split(b'\x7E')
    items = {}
    for fn in fields:
        if fn == b'':
            continue
        field_id = fn[0]
        field_val = fn[1:]

        if field_id == 0x01:
            items['ver'] = int(field_val.hex(), 16)
        elif field_id == 0x02:
            items['clientId/VIN'] = field_val.decode('ascii').strip('\x00')
        elif field_id == 0x04:
            items['seq'] = int(field_val.hex(), 16)
        elif field_id == 0x05:
            items['service'] = int(field_val.hex(), 16)
        elif field_id == 0x06:
            items['message'] = field_val.decode('ascii').strip('\x00')
        elif field_id == 0x07:
            items['time'] = decode_packed_time(field_val.hex()) #field_val.hex()
        elif field_id == 0x09:
            items['length'] = int(field_val.hex(), 16)
        elif field_id == 0x10:
            items['DataMining'] = get_sub_receive_gateway(field_val)
        else:
            items[f"{field_id:02X}"] = f"0x{field_val.hex()}"
    
    return items

@bp.route('/vca/vhlReceiveGateway', methods=['POST'])
def vhl_receive_gateway():
    current_app.logger.info(f"[{request.method}]{request.url}")
    # 原始二进制数据
    data = request.get_data()

    items=get_receive_gateway(data)

    #print(items)
    current_app.logger.info(f"gateway = pdsn:{items.get('clientId/VIN')}")

    # 构建完整目录路径
    date_str = datetime.now().strftime('%Y%m%d')
    now = datetime.now()
    unique_id = now.strftime('%Y%m%d%H%M%S%f')[:-3]
    filename_json = f"{items.get('clientId/VIN')}_{unique_id}.json"
    filename_bin = f"{items.get('clientId/VIN')}_{unique_id}.bin"
    upload_dir = os.path.join(BASE_RUNTIME_PATH, 'uploads', date_str)
    save_path_json = os.path.join(upload_dir, filename_json)
    save_path_bin = os.path.join(upload_dir, filename_bin)

    # 确保目录存在 (相当于 mkdir -p)
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir, mode=0o755, exist_ok=True)
    try:
        with open(save_path_json, 'w', encoding='utf-8') as f:
            # indent=4 使输出格式美观，ensure_ascii=False 允许中文正常显示
            json.dump(items, f, ensure_ascii=False, indent=4)
        with open(save_path_bin, "wb") as f:
            f.write(data)
    except Exception as e:
        current_app.logger.warning(f"save gateway error: {e}")

    return 'success', 200  # 仅响应200

@bp.route('/ReceiveGateway/<filePath>' )
def get_filepath_receive_gateway(filePath):
    file_dir = os.path.join(BASE_RUNTIME_PATH, 'uploads', filePath )
    if os.path.exists(file_dir):
        DIR =Path(file_dir)
        files = sorted(
            #(p for p in DIR.iterdir() if p.is_file()),   # 排除子目录
            (p for p in DIR.iterdir() if p.is_file() and p.suffix == ".bin"),
            key=lambda p: p.stat().st_mtime,
        )
        s=[]
        for f in files:
            #print(f)
            data=Path(f).read_bytes()
            items=get_receive_gateway(data)
            a=items.get('DataMining')
            b=a.get('DetailInfo')
            c1=b.get('总里程(TotalMileage)')
            if c1==0:
                continue
            c2=str(b.get('车速(CurrentSpeed)'))
            c3=items.get('时间')
            
            s.append(f'[{f.stat().st_atime},{c3}]')#,{c1},{c2}
        text=','.join(s)
        return text
    else:
        return f"path {file_dir} not found", 404

@bp.route('/ReceiveGateway/<date>/<file>' )
def get_file_receive_gateway(date,file):
    file_dir = os.path.join(BASE_RUNTIME_PATH, 'uploads', date, file)
    if os.path.exists(file_dir):
        data=Path(file_dir).read_bytes()

        items=get_receive_gateway(data)

        response = jsonify(items)
        response.content_type = 'application/json; charset=utf-8'
        return response
    
    return f"file {Path(file_dir).absolute()} not found", 404

