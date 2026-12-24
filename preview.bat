@echo off
rem Double-click to preview the site in your browser. Close this window to stop.
cd /d "%~dp0"
python build.py --serve --open
pause
