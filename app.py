# -*- coding: utf-8 -*-
"""短视频工坊 ShortVideoForge —— 步骤式中文 Web 界面（原创）。

运行：python app.py  然后浏览器打开 http://127.0.0.1:8765
只用 Python 标准库，无需安装框架。Key 只在本次运行内存中使用，不落盘。
"""
import html
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import core

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PORT = 8765

PAGE = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>短视频工坊 ShortVideoForge</title>
<style>
body{font-family:"Microsoft YaHei",sans-serif;background:#10131a;color:#e8eaf0;margin:0}
.wrap{max-width:860px;margin:0 auto;padding:24px}
h1{font-size:28px} .sub{color:#9aa3b2}
.step{background:#1a1f2b;border:1px solid #2a3145;border-radius:12px;padding:16px 20px;margin:16px 0}
.step h2{font-size:17px;margin:0 0 10px;color:#ffd166}
label{display:block;margin:8px 0 4px;color:#c6ccd9;font-size:14px}
input,textarea{width:100%;box-sizing:border-box;background:#0d1017;color:#fff;border:1px solid #333c55;border-radius:8px;padding:9px}
button{background:#ffd166;color:#111;border:0;border-radius:10px;padding:13px 34px;font-size:17px;cursor:pointer}
pre{background:#0d1017;border-radius:8px;padding:12px;white-space:pre-wrap}
a{color:#7cc7ff}
</style></head><body><div class="wrap">
<h1>🎬 短视频工坊 <span class="sub">ShortVideoForge</span></h1>
<p class="sub">输入主题 → 文案 → 素材 → 配音 → 字幕 → 音乐 → 竖屏短视频。本地运行，不跑视频大模型，普通电脑可用。</p>
<form method="post" action="/generate">
<div class="step"><h2>第 1 步 · 主题（可批量，每行一个）</h2>
<textarea name="topics" rows="4" placeholder="人类为什么会做梦&#10;三分钟学会泡好一杯茶">人类为什么会做梦</textarea></div>
<div class="step"><h2>第 2 步 · 文案与素材（都可留空走免费路径）</h2>
<label>本地素材文件夹（优先使用，留空用项目 materials 文件夹）</label>
<input name="materials_dir" placeholder="例如 D:\\素材">
<label>Pexels API Key（可选，免费申请，用于自动下载竖屏素材）</label>
<input name="pexels_key" type="password">
<label>文案 API 地址（OpenAI 兼容，可选；留空用内置模板）</label>
<input name="api_base" placeholder="https://api.deepseek.com/v1">
<label>文案 API Key（可选，费用自理）</label>
<input name="api_key" type="password">
<label>文案模型名（可选）</label>
<input name="api_model" placeholder="deepseek-chat"></div>
<div class="step"><h2>第 3 步 · 配音、字幕与音乐</h2>
<label><input type="checkbox" name="use_tts" checked style="width:auto"> 使用 edge-tts 配音（需 pip install edge-tts，未装自动降级无配音）</label>
<label>配音音色</label>
<input name="voice" value="zh-CN-XiaoxiaoNeural">
<label>背景音乐 mp3 路径（可选，本地文件）</label>
<input name="bgm_path" placeholder="例如 D:\\music\\bgm.mp3">
<label>每句画面秒数（无配音时生效）</label>
<input name="segment_seconds" value="3"></div>
<div class="step"><h2>第 4 步 · 生成</h2>
<button type="submit">开始生成短视频</button>
<p class="sub">生成结果保存在项目 outputs 文件夹，每条含 video.mp4、script.txt、subtitles.srt。</p></div>
</form>
__RESULT__
</div></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body, ctype="text/html; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/outputs/"):
            rel = urllib.parse.unquote(self.path[len("/outputs/"):])
            path = os.path.normpath(os.path.join(BASE_DIR, "outputs", rel))
            if path.startswith(os.path.join(BASE_DIR, "outputs")) and os.path.isfile(path):
                ctype = "video/mp4" if path.endswith(".mp4") else "application/octet-stream"
                with open(path, "rb") as f:
                    return self._send(f.read(), ctype)
            self.send_response(404)
            return self.end_headers()
        self._send(PAGE.replace("__RESULT__",""))

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        form = urllib.parse.parse_qs(self.rfile.read(length).decode("utf-8"))
        get = lambda k: (form.get(k) or [""])[0].strip()
        cfg = {
            "materials_dir": get("materials_dir"),
            "pexels_key": get("pexels_key"),
            "api_base": get("api_base"),
            "api_key": get("api_key"),
            "api_model": get("api_model"),
            "voice": get("voice"),
            "bgm_path": get("bgm_path"),
            "segment_seconds": get("segment_seconds") or 3,
            "use_tts": "use_tts" in form,
        }
        logs = []
        topics = get("topics").splitlines()
        results = core.batch(topics, cfg, logs.append)
        items = []
        for r in results:
            if r.get("video"):
                rel = os.path.relpath(r["video"], os.path.join(BASE_DIR, "outputs"))
                items.append(f'<li>{html.escape(r["topic"])}：'
                             f'<a href="/outputs/{urllib.parse.quote(rel)}">▶ 观看/下载 video.mp4</a></li>')
            else:
                items.append(f'<li>{html.escape(r["topic"])}：失败 {html.escape(r.get("error", ""))}</li>')
        result = ("<div class='step'><h2>生成结果</h2><ul>" + "".join(items) +
                  "</ul><pre>" + html.escape("\n".join(logs)) + "</pre></div>")
        self._send(PAGE.replace("__RESULT__",result))


if __name__ == "__main__":
    print(f"短视频工坊已启动：http://127.0.0.1:{PORT} （Ctrl+C 停止）")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
