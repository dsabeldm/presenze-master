@echo off
pyinstaller presenze_master.spec --clean
echo.
echo Build completata. Exe in: dist\PresenzeMaster.exe
pause
