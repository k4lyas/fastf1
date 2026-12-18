@echo off
timeout /t 15 /nobreak >nul
cd /d "D:\Projects\f1_analytics_bot"
start "" "D:\Python\pythonw.exe" "D:\Projects\f1_analytics_bot\f1.py"