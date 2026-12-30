@echo off
cd /d "%~dp0"
set "PK=%~dp0"
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe' or Name='python.exe'\" | Where-Object { $_.CommandLine -like '*panel.py*' -and $_.CommandLine -like ('*'+$env:PK+'*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
