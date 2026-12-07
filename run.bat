@echo off
chcp 65001 >nul
cd /d %~dp0
echo 短视频工坊 ShortVideoForge 启动中...
echo 浏览器打开 http://127.0.0.1:8765
start http://127.0.0.1:8765
python app.py
pause
