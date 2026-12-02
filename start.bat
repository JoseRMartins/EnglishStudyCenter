@echo off
rem English Study Center - inicia o servidor local e abre o navegador.
rem Nao instala nada e nao gera audio. Para encerrar, feche esta janela.
setlocal
cd /d "%~dp0"
title English Study Center
if not exist ".venv\Scripts\python.exe" (
  echo Ambiente .venv nao encontrado nesta pasta.
  echo Refaca a etapa 0 ^(ambiente^) antes de usar o start.bat.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" run.py --open
if errorlevel 1 (
  echo.
  echo O servidor terminou com erro. Veja a mensagem acima.
  pause
)
endlocal
