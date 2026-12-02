@echo off
rem Doble clic UNA vez: crea la base "tlaloc", sus tablas y el usuario tlaloc en MySQL de esta PC.
rem Te pide la contrasena de root de MySQL (la que pusiste al instalar MySQL). Se puede repetir sin borrar datos.
chcp 65001 >nul
cd /d "%~dp0"
set "MYSQL="
for /d %%D in ("C:\Program Files\MySQL\MySQL Server *") do if exist "%%D\bin\mysql.exe" set "MYSQL=%%D\bin\mysql.exe"
if not defined MYSQL (
  echo No encontre mysql.exe en C:\Program Files\MySQL. Corre schema.sql desde Workbench con root.
  pause >nul
  exit /b 1
)
echo Usando %MYSQL%
echo Escribe la contrasena de root de MySQL y presiona Enter:
"%MYSQL%" -u root -p --default-character-set=utf8mb4 < schema.sql
if errorlevel 1 (
  echo.
  echo Fallo. Revisa la contrasena de root y que el servicio MySQL este prendido.
  pause >nul
  exit /b 1
)
echo.
echo Listo. Probando el usuario tlaloc...
if exist ".venv-win\Scripts\python.exe" (
  ".venv-win\Scripts\python.exe" -c "import mysql.connector,config; c=mysql.connector.connect(**config.MYSQL); cur=c.cursor(); cur.execute('SHOW TABLES'); print('MySQL OK, tablas:', ', '.join(r[0] for r in cur.fetchall()))"
)
echo.
echo Ahora abre iniciar.bat: debe decir "Base de datos .... MySQL · base tlaloc".
pause >nul
