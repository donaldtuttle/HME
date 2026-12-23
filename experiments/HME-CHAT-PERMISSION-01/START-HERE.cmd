@echo off
setlocal EnableExtensions DisableDelayedExpansion
title HME Chatbot Test - GPT-OSS 20B
pushd "%~dp0" || goto :folder
if not exist "bootstrap.py" goto :folder
set "PYTHONUTF8=1"
set "PYTHONUNBUFFERED=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "OPENBLAS_NUM_THREADS=1"
set "OMP_NUM_THREADS=1"
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 goto :usepy
python -c "import sys" >nul 2>nul
if not errorlevel 1 goto :usepython
echo Install 64-bit Python 3.10 or newer, then open this launcher again.
set "RESULT=1"
goto :finish
:usepy
py -3 bootstrap.py
set "RESULT=%ERRORLEVEL%"
goto :finish
:usepython
python bootstrap.py
set "RESULT=%ERRORLEVEL%"
:finish
echo.
pause
popd
exit /b %RESULT%
:folder
echo Extract ALL files from the ZIP into a writable folder, then open START-HERE.cmd there.
echo.
pause
exit /b 1
