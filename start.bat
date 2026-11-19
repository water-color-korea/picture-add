@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul || (echo [오류] 파이썬이 설치되어 있지 않습니다. python.org 에서 설치해 주세요. & pause & exit /b)
python -c "import PIL, tkinterdnd2" 2>nul || (echo 필요한 패키지 설치 중... & python -m pip install pillow tkinterdnd2)
python -c "import pillow_heif" 2>nul || python -m pip install pillow-heif >nul 2>nul
for /f "delims=" %%i in ('python -c "import sys,os;print(os.path.join(os.path.dirname(sys.executable),'pythonw.exe'))"') do set "PYW=%%i"
start "" "%PYW%" "%~dp0picture_add.py" %*
