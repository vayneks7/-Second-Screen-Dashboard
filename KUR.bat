@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
py -3 -c "exit()" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "exit()" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Python bulunamadi, kuruluyor...
  winget install -e --id Python.Python.3.13 --accept-package-agreements --accept-source-agreements
  echo Kurulum bitince bu pencereyi kapatip KUR.bat dosyasini tekrar calistirin.
  pause
  exit /b
)
echo Gerekli paketler indiriliyor, internet hizina gore birkac dakika surebilir...
%PY% -m pip install -r requirements.txt
if errorlevel 1 (echo Paketler kurulamadi. & pause & exit /b)
%PY% ayarlar.py
if errorlevel 1 pause
