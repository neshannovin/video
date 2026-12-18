@echo off
setlocal
cd /d "%~dp0"

py -3.11 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --windowed --name BatchVideoStudio --collect-all imageio_ffmpeg --collect-all cv2 --hidden-import PySide6.QtSvg --hidden-import PySide6.QtNetwork main.py
if errorlevel 1 goto failed

echo.
echo Build complete: dist\BatchVideoStudio\BatchVideoStudio.exe
pause
exit /b 0

:failed
echo.
echo Build failed. Review the error above.
pause
exit /b 1
