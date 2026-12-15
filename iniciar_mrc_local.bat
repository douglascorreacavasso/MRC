@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0.venv-calculos\Scripts\python.exe"
if not exist "%PY%" (
  py -3 -m venv "%~dp0.venv-calculos"
  if errorlevel 1 goto erro
)
"%PY%" -c "import numpy" >nul 2>&1
if errorlevel 1 (
  "%PY%" -m pip install numpy
  if errorlevel 1 goto erro
)
"%PY%" ferramentas\calculos_servidor.py
if errorlevel 1 goto erro
exit /b 0
:erro
echo Falha ao abrir MRC local. Verifique Python e as mensagens acima.
pause
exit /b 1
