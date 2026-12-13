@echo off
setlocal
cd /d "%~dp0"
rem Inicia o supervisor que mantém as levas rodando até concluir.
rem Acompanhe em MEGA_REAL\duas_levas_status.json e MEGA_REAL\RELATORIO_DUAS_LEVAS.md
set "PYTHONW=%LOCALAPPDATA%\Python\pythoncore-3.14-64\pythonw.exe"
if not exist "%PYTHONW%" set "PYTHONW=pythonw"
start "" "%PYTHONW%" ferramentas\mrc_supervisor.py
echo Supervisor iniciado.
timeout /t 3 >nul
