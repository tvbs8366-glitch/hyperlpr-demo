# HyperLPR 车牌识别演示

上传一张车牌照片，AI 认出车牌号。只认车牌，不开杆。

用的开源项目 [HyperLPR](https://github.com/szad670401/HyperLPR)（中国车牌专用，Apache-2.0）。

## 跑起来

```bash
pip install hyperlpr3
uvicorn app:app --host 0.0.0.0 --port 8081
```

打开 `http://localhost:8081/?access=hyperlpr-747`，上传照片或点“用示例图片试试”。

## 说明

- 示例图实测：沪AF71017，可信度 99.5%
- 照片只在服务器上认一下，不保存
- 访问要带 `?access=hyperlpr-747`，否则 403
