@echo off
rem TravelMind 前端 Mock 一键启动脚本（仅用于前端 mock 演示）。
rem 不启动 Python 后端，不连接真实 travel-data / LLM。
setlocal
cd /d "%~dp0frontend"

where python >nul 2>nul
if %errorlevel%==0 (
  set "PY=python"
) else (
  set "PY=py"
)

echo Starting TravelMind frontend mock at http://127.0.0.1:5173 ...
start "TravelMind Mock Server" cmd /c "%PY% -m http.server 5173"
timeout /t 2 >nul
start "" "http://127.0.0.1:5173"
endlocal
