@echo off
setlocal
cd /d "%~dp0"

set "PY=.venv\Scripts\pythonw.exe"
if exist "%PY%" goto :run

set "PY=%~dp0..\..\..\Dummy_Archive_只读资料\GPT Dummy data\qt_env\Scripts\pythonw.exe"
if exist "%PY%" goto :run

set "PY=pythonw"

:run
start "" "%PY%" "%~dp0main.py"
