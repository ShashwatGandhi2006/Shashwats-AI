@echo off
setlocal
 title Shashwat's AI Launcher
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start_NexusAI.ps1"
if errorlevel 1 pause
