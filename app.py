#!/usr/bin/env python3
"""HyperLPR 车牌识别演示：上传一张车牌照片，认出车牌号。

用法：uvicorn app:app --host 0.0.0.0 --port 8081
访问要带 ?access=hyperlpr-747，否则 403。
"""
import base64
import io

import cv2
import numpy as np
import hyperlpr3 as lpr3
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse

ACCESS = "hyperlpr-747"
catcher = lpr3.LicensePlateCatcher()

app = FastAPI()

PAGE = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>车牌识别演示</title>
<style>
body{background:#0d1117;color:#e6edf3;font-family:sans-serif;margin:0;padding:20px}
h1{font-size:32px} p{font-size:20px;line-height:1.6}
.card{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:20px;max-width:720px;margin:0 auto}
input[type=file]{font-size:20px;margin:12px 0}
button{font-size:22px;padding:12px 28px;background:#238636;color:#fff;border:0;border-radius:8px;cursor:pointer}
#result{margin-top:20px;font-size:24px}
#result .plate{font-size:44px;font-weight:bold;color:#3fb950}
img{max-width:100%;border-radius:8px;margin-top:12px}
.note{color:#8b949e;font-size:17px}
</style></head><body><div class="card">
<h1>🚗 车牌识别演示</h1>
<p>上传一张带车牌的照片，AI 会认出车牌号。只认车牌，不开杆。</p>
<form id="f"><input type="file" name="file" accept="image/*" required>
<br><button type="submit">识别车牌</button></form>
<p><button id="sample" type="button">用示例图片试试</button></p>
<div id="result"></div>
<p class="note">用的开源项目 HyperLPR（中国车牌专用）。照片只在服务器上认一下，不保存。</p>
</div><script>
const acc = new URLSearchParams(location.search).get('access');
const res = document.getElementById('result');
document.getElementById('f').addEventListener('submit', async (e) => {
  e.preventDefault();
  res.innerHTML = '识别中…';
  const fd = new FormData(e.target);
  const r = await fetch('/recognize?access=' + acc, {method: 'POST', body: fd});
  const d = await r.json();
  show(d);
});
document.getElementById('sample').addEventListener('click', async () => {
  res.innerHTML = '识别中…';
  const r = await fetch('/sample?access=' + acc);
  const d = await r.json();
  show(d);
});
function show(d) {
  if (d.error) { res.innerHTML = '❌ ' + d.error; return; }
  if (!d.plates || !d.plates.length) { res.innerHTML = '没认出车牌，换张清楚点的照片试试。'; return; }
  let h = '';
  d.plates.forEach(p => {
    h += '<div>车牌：<span class="plate">' + p.plate + '</span><br>可信度：' + (p.confidence * 100).toFixed(1) + '%</div>';
  });
  if (d.image) h += '<img src="data:image/jpeg;base64,' + d.image + '">';
  res.innerHTML = h;
}
</script></body></html>
"""


def annotate(img, plates):
    for p in plates:
        x1, y1, x2, y2 = [int(v) for v in p["box"]]
        cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 3)
        cv2.putText(img, p["plate"], (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return base64.b64encode(buf.tobytes()).decode() if ok else None


def recognize(img):
    raw = catcher(img)
    plates = []
    for plate, conf, _type, box in raw:
        plates.append({
            "plate": str(plate),
            "confidence": float(conf),
            "box": [int(v) for v in box],
        })
    return {"plates": plates, "image": annotate(img, plates)}


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    if request.query_params.get("access") != ACCESS:
        return HTMLResponse("需要正确的访问链接。", status_code=403)
    return PAGE


@app.post("/recognize")
async def recognize_upload(request: Request, file: UploadFile = File(...)):
    if request.query_params.get("access") != ACCESS:
        return JSONResponse({"error": "需要正确的访问链接。"}, status_code=403)
    data = await file.read()
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return {"error": "图片读不出来，换一张试试。"}
    try:
        return recognize(img)
    except Exception as e:
        return {"error": f"识别失败：{e}"}


@app.get("/sample")
def sample(request: Request):
    if request.query_params.get("access") != ACCESS:
        return JSONResponse({"error": "需要正确的访问链接。"}, status_code=403)
    import urllib.request
    url = "https://koss.iyong.com/swift/v1/iyong_public/iyong_2596631159095872/image/20190221/1550713902741045679.jpg"
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            data = r.read()
    except Exception as e:
        return {"error": f"示例图下载失败：{e}"}
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return {"error": "示例图读不出来。"}
    try:
        return recognize(img)
    except Exception as e:
        return {"error": f"识别失败：{e}"}
