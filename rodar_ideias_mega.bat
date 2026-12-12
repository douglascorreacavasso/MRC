@echo off
setlocal
cd /d "%~dp0"
py ferramentas\executar_ideias_mrc.py SIGNO_SORTE_HOLDOUT10_06DEZ\FUSAO_HISTORICA_20_36\CONCURSO_A_CONCURSO.json MEGA_REAL\EXECUCAO_IDEIAS.json --fila MEGA_REAL\fila_ideias.sqlite
exit /b %errorlevel%
