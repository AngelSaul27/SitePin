@echo off
setlocal
set "SITEPIN_POWERSHELL=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if exist "%SystemRoot%\Sysnative\WindowsPowerShell\v1.0\powershell.exe" set "SITEPIN_POWERSHELL=%SystemRoot%\Sysnative\WindowsPowerShell\v1.0\powershell.exe"
"%SITEPIN_POWERSHELL%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0SitePIN.ps1"
