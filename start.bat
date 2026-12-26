@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 goto normal
for %%V in (3.12 3.13 3.11 3.10 3.14 3) do (
  py -%%V -c "import sys;sys.exit(sys.version_info[:2]<(3,10))" >nul 2>&1
  if not errorlevel 1 (
    py -%%V start.py %*
    goto finish
  )
)
:normal
python -c "import sys;sys.exit(sys.version_info[:2]<(3,10))" >nul 2>&1
if errorlevel 1 goto missing
python start.py %*
:finish
if errorlevel 1 pause
exit /b
:missing
echo Install Python 3.10 or newer from https://www.python.org/downloads/
echo Choose 64-bit Python 3.12 for the bundled offline setup. Enable Add Python to PATH.
pause
