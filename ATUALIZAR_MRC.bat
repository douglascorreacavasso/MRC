@echo off
chcp 65001 >nul
title Atualizar MRC: gerar instalador, fechar, instalar e abrir
rem Gera o instalador do codigo desta pasta; so fecha o MRC depois que o instalador novo existir.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0ferramentas_instalador\gerar_instalador.ps1" -SemAbrirPasta
if errorlevel 1 (
  echo Falhou ao gerar. O MRC aberto nao foi tocado.
  echo erro-gerar>"%~dp0instalador_gerado\atualizacao.status"
  pause
  exit /b 1
)
echo gerado>"%~dp0instalador_gerado\atualizacao.status"
echo Fechando o MRC (os calculos gravam o checkpoint e continuam ao abrir)...
taskkill /IM MRC.exe >nul 2>&1
set /a N=0
:espera
set "ABERTO="
tasklist /FI "IMAGENAME eq MRC.exe" 2>nul | find /I "MRC.exe" >nul && set ABERTO=1
tasklist /FI "IMAGENAME eq MrcBackend.exe" 2>nul | find /I "MrcBackend.exe" >nul && set ABERTO=1
if not defined ABERTO goto instala
set /a N+=1
if %N% GEQ 60 (
  echo O MRC nao fechou em 5 minutos. Feche a janela dele e rode INSTALAR_SILENCIOSO.bat.
  echo erro-fechar>"%~dp0instalador_gerado\atualizacao.status"
  pause
  exit /b 1
)
ping -n 6 127.0.0.1 >nul
goto espera
:instala
echo instalando>"%~dp0instalador_gerado\atualizacao.status"
call "%~dp0instalador_gerado\INSTALAR_SILENCIOSO.bat"
