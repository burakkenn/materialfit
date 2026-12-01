@echo off
cd /d "%~dp0"
title MaterialFit
echo MaterialFit aciliyor... (kapatmak icin bu pencereyi kapat)
".venv\Scripts\streamlit.exe" run app.py --server.port 8502 --browser.gatherUsageStats false
