@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
g++ -std=c++17 -O3 -static -shared -s raster.cpp -o raster.dll || exit /b 1
"%PY%" icon.py || exit /b 1
"%PY%" -m PyInstaller -y --windowed --onedir --distpath dist/2.4 --workpath build/2.4 --name rimi --icon arm.ico --add-data "arm.ico;." --add-data "style.qss;." --add-data "robot.npz;." --add-binary "raster.dll;." main.py
if errorlevel 1 exit /b 1
xcopy /E /I /Y licenses dist\2.4\rimi\licenses >nul
copy /Y README.md dist\2.4\rimi\README.md >nul
xcopy /E /I /Y docs dist\2.4\rimi\docs >nul
