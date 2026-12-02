@echo off
rem Doble clic UNA vez (pide permiso de administrador): deja entrar al ESP32 y al celular
rem a los puertos de Tlaloc (1883 MQTT y 5050 pagina web) en redes privadas y publicas.
net session >nul 2>&1
if errorlevel 1 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
netsh advfirewall firewall delete rule name="Tlaloc MQTT 1883" >nul 2>&1
netsh advfirewall firewall delete rule name="Tlaloc web 5050" >nul 2>&1
netsh advfirewall firewall add rule name="Tlaloc MQTT 1883" dir=in action=allow protocol=TCP localport=1883 profile=private,public
netsh advfirewall firewall add rule name="Tlaloc web 5050" dir=in action=allow protocol=TCP localport=5050 profile=private,public
echo.
echo Listo: puertos 1883 y 5050 abiertos para el ESP32 y el celular.
pause >nul