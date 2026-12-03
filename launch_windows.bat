@echo off
setlocal
cd /d "%~dp0"
set "ENV=.venv311"
if not exist "%ENV%\Scripts\python.exe" (
  py -3.11 -c "import struct; assert struct.calcsize('P') == 8" >nul 2>&1
  if errorlevel 1 goto missing
  py -3.11 -m venv "%ENV%"
  if errorlevel 1 goto failed
)
"%ENV%\Scripts\python.exe" -c "import sys,struct; assert sys.version_info[:2] == (3,11) and struct.calcsize('P') == 8"
if errorlevel 1 goto failed
"%ENV%\Scripts\python.exe" -m pip install --only-binary=:all: --upgrade pip setuptools wheel
if errorlevel 1 goto failed
"%ENV%\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
"%ENV%\Scripts\python.exe" -m pip check
if errorlevel 1 goto failed
"%ENV%\Scripts\python.exe" -m streamlit run app.py
if errorlevel 1 goto failed
exit /b 0
:missing
echo Install 64-bit Python 3.11 alongside your existing Python 3.15.
echo Download from https://www.python.org/downloads/windows/
echo Then run this launcher again. No need to uninstall Python 3.15.
pause
exit /b 1
:failed
echo Setup or launch failed. Review the error above. No source compilation is allowed.
pause
exit /b 1
