@echo off
echo Building Memo App...
cd /d "%~dp0"
pyinstaller --onefile --noconsole --name "备忘录" main.py
echo Build complete!
echo Executable location: dist\备忘录.exe
pause
