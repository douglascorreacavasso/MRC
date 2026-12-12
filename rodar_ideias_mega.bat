@echo off
setlocal
cd /d "%~dp0"
set "LOG=MEGA_REAL\fila_ideias.log"
echo Executando as receitas disponiveis da fila Mega...
where py >nul 2>&1
if errorlevel 1 (
    set "PYTHON=python"
) else (
    set "PYTHON=py"
)
call :executar > "%LOG%" 2>&1
set "RESULTADO=%errorlevel%"
type "%LOG%"
echo Log: "%CD%\%LOG%"
if /i not "%~1"=="--sem-pausa" pause
exit /b %RESULTADO%

:executar
%PYTHON% -c "import numpy"
if errorlevel 1 (
    echo Python ou NumPy indisponivel. Instale o Python e execute: %PYTHON% -m pip install numpy
    exit /b 2
)
%PYTHON% ferramentas\executar_ideias_mrc.py SIGNO_SORTE_HOLDOUT10_06DEZ\FUSAO_HISTORICA_20_36\CONCURSO_A_CONCURSO.json MEGA_REAL\EXECUCAO_IDEIAS_LOCAL.json --fila MEGA_REAL\fila_ideias.sqlite
exit /b %errorlevel%
