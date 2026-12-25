@echo off
title SongSnitch
cd /d "%~dp0"
.venv\Scripts\python.exe -m songsnitch || pause
