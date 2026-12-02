@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=C:\Users\Lenovo\AppData\Local\Temp\petenv\Scripts\python.exe"
if exist "%PY%" (
  "%PY%" pet3d_p0.py
) else (
  python pet3d_p0.py
)
if errorlevel 1 pause
