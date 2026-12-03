@echo off
cd /d "%~dp0"
title MaterialFit
echo MaterialFit aciliyor... (kapatmak icin bu pencereyi kapat)
".venv\Scripts\python.exe" -m uvicorn server.main:app --host 127.0.0.1 --port 8502
