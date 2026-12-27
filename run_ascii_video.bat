@echo off
start "" /D "%~dp0" cmd /k "mode con cols=160 lines=42 & py ascii_video.py --mode save --horizontal --width 120"
