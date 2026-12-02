@echo off
rem Doble clic para prender el servidor de Tlaloc en Windows (broker MQTT + base de datos + pagina web).
rem La primera vez instala lo necesario en servidor\.venv-win (tarda ~1 min y necesita internet).
rem No toca servidor\.venv (ese es el de la Mac).
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv-win\Scripts\python.exe" (
  echo Primera vez: instalando dependencias en servidor\.venv-win ...
  py -3 -m venv .venv-win || python -m venv .venv-win || goto fallo
  ".venv-win\Scripts\python.exe" -m pip install -q --upgrade pip
  ".venv-win\Scripts\python.exe" -m pip install -q -r requirements.txt || goto fallo
)
".venv-win\Scripts\python.exe" servidor.py
echo.
echo El servidor se apago. Presiona una tecla para cerrar.
pause >nul
exit /b 0

:fallo
echo No se pudieron instalar las dependencias. Hay internet? Esta instalado Python 3 (py)?
pause >nul
exit /b 1
