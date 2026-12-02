@echo off
rem Doble clic para correr el simulador del ESP32 en Windows (con el servidor ya prendido).
rem Opciones: simular.bat --lluvia | --turbia | --pot 12
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv-win\Scripts\python.exe" (
  echo Primero abre iniciar.bat
  pause >nul
  exit /b 1
)
".venv-win\Scripts\python.exe" simular_esp32.py %*
pause
