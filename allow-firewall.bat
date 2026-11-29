@echo off
:: Lets phones on your shop Wi-Fi reach PrintDrop. Right-click > Run as administrator.
net session >nul 2>&1 || (
  echo Please right-click this file and choose "Run as administrator".
  pause
  exit /b 1
)
netsh advfirewall firewall delete rule name="PrintDrop" >nul 2>&1
netsh advfirewall firewall add rule name="PrintDrop" dir=in action=allow protocol=TCP localport=8080 profile=private,domain
echo.
echo Done. Make sure your Wi-Fi is set to a "Private" network in Windows settings.
pause
