@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "VERSION=2.6"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
    echo Missing %PY%. Follow the setup steps in studio\HGLStudio-Qt\README.md.
    exit /b 1
)
if not exist robot.npz (
    "%PY%" -E -s prepare.py || exit /b 1
)
g++ -std=c++17 -O3 -static -shared -s raster.cpp -o raster.dll || exit /b 1
"%PY%" -E -s icon.py || exit /b 1
"%PY%" -E -s -m PyInstaller -y --windowed --onedir --distpath dist/%VERSION% --workpath build/%VERSION% --name rimi --icon arm.ico --add-data "arm.ico;." --add-data "style.qss;." --add-data "robot.npz;." --add-binary "raster.dll;." main.py
if errorlevel 1 exit /b 1
xcopy /E /I /Y licenses dist\%VERSION%\rimi\licenses >nul || exit /b 1
copy /Y README.md dist\%VERSION%\rimi\README.md >nul || exit /b 1
xcopy /E /I /Y docs dist\%VERSION%\rimi\docs >nul || exit /b 1
