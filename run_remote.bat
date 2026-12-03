@echo off
cd /d "%~dp0"
set "CLOUDFLARED_CMD=cloudflared"
where cloudflared >nul 2>&1
if errorlevel 1 (
    if exist "%ProgramFiles(x86)%\cloudflared\cloudflared.exe" (
        set "CLOUDFLARED_CMD=%ProgramFiles(x86)%\cloudflared\cloudflared.exe"
    ) else if exist "%ProgramFiles%\cloudflared\cloudflared.exe" (
        set "CLOUDFLARED_CMD=%ProgramFiles%\cloudflared\cloudflared.exe"
    ) else (
        echo [ERROR] cloudflared is not installed or not in PATH.
        echo Install it with: winget install --id Cloudflare.cloudflared -e
        pause
        exit /b 1
    )
)
call venv\Scripts\activate
start "FaceSecure Dashboard" cmd /k "venv\Scripts\python -m streamlit run dashboard.py --server.headless true"
start "FaceSecure Tunnel (Copy trycloudflare.com URL)" cmd /k ""%CLOUDFLARED_CMD%" tunnel --url http://localhost:8501"
venv\Scripts\python main.py
