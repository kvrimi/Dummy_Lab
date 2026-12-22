@echo off
setlocal
cd /d "%~dp0" || exit /b 1

set "PY=.venv\Scripts\pythonw.exe"
for %%F in ("%PY%" "robot.npz" "raster.dll") do (
    if not exist "%%~F" (
        echo Missing %%~F. Follow the setup steps in studio\HGLStudio-Qt\README.md.
        pause
        exit /b 1
    )
)
start "" "%PY%" -E -s main.py
