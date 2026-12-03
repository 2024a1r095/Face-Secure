@echo off
cd /d "%~dp0"
call venv\Scripts\activate
start "FaceSecure Dashboard" cmd /k "venv\Scripts\python -m streamlit run dashboard.py"
venv\Scripts\python main.py
