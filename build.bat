@echo off
pip install -r requirements.txt pyinstaller
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
pyinstaller --noconfirm --onefile --noconsole --uac-admin ^
  --name WinToolbox ^
  app.py
echo.
echo Готово: dist\WinToolbox.exe
pause