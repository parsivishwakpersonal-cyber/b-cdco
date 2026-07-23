@echo off
cd /d "%~dp0"

echo ===========================================
echo  Remote Desktop - Getting connection info
echo ===========================================
echo.
echo Make sure your laptop is connected to the phone hotspot.
echo.
echo Current IP addresses (use the first one that works):
python -c "import socket; [print(f'http://{ip}:5000') for ip in set([i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None) if i[0]==2 and not i[4][0].startswith('127.')])]"
echo.
echo Password: 12345678
echo.
echo Starting server in background...
echo The server will keep running even after this window closes.
echo.

REM Delete old info file so we know the new one is fresh
if exist connection_info.txt del connection_info.txt

REM Start main.py with pythonw.exe (no console window)
start "" pythonw.exe "%~dp0main.py"

echo Server started! You can now close this window.
echo If you ever need the link again, open the file:
echo %~dp0connection_info.txt
pause