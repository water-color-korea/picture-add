@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 최신 버전 받는 중...
git pull
python -m pip install --upgrade pillow tkinterdnd2 >nul 2>nul
echo 업데이트 완료.
timeout /t 2 >nul
