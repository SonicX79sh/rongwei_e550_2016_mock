"""软件更新（高价值）。

原路径：/Nviauth/ApkDownload.xml
"""

from flask import Blueprint, Response, request, current_app

bp = Blueprint('ota', __name__,)

#导航ota升级接口
#经反编译推理接口无后续链路实现下载升级安装
@bp.route('/Nviauth/ApkDownload.xml', methods=['GET', 'POST'])
def apk_download():
    current_app.logger.info(f"[{request.method}]{request.url}")
    pdsn = request.values.get('pdsn', '')
    mapversion = request.values.get('mapversion', '')
    current_app.logger.info(f"ota = pdsn:{pdsn}, ver:{mapversion}")

    xml_body = '''<?xml version="1.0" encoding="UTF-8"?>
<response code="E00000000">
    <description>success</description>
    <apkurl>http://xxx/PateoNavi_new.apk</apkurl>
    <apkversion>99</apkversion>
    <apkname>NaviAppV3_TOC_Release.apk</apkname>
</response>'''
    return Response(xml_body, mimetype='application/xml')
