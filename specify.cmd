@echo off
setlocal
set "PYTHONUTF8=1"
"%~dp0.venv\Scripts\python.exe" -X utf8 -c "from specify_cli import main; main()" %*
exit /b %errorlevel%
