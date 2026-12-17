@echo off
setlocal
title ResumeAI
cd /d "%~dp0backend"

rem Find Python 3.11, 3.12 or 3.13 (the AI libraries don't support 3.14 yet).
set "PY="
for %%V in (3.12 3.11 3.13) do (
  if not defined PY (
    py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
  )
)
if not defined PY (
  python -c "import sys; sys.exit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1 && set "PY=python"
)
if not defined PY goto nopython

if not exist "venv\Scripts\python.exe" (
  echo Creating a private Python environment for the app ^(one time^)...
  %PY% -m venv venv
  if errorlevel 1 goto venvfail
)

"venv\Scripts\python.exe" launcher.py
echo.
pause
exit /b

:nopython
echo.
echo   Python 3.11, 3.12 or 3.13 is needed and was not found.
echo.
echo   1. Download Python 3.12 from https://www.python.org/downloads/windows/
echo   2. In the installer, tick "Add python.exe to PATH".
echo   3. Double-click START.bat again.
echo.
start "" "https://www.python.org/downloads/windows/"
pause
exit /b 1

:venvfail
echo.
echo   Could not create the Python environment. Delete the folder backend\venv
echo   if it exists, then run START.bat again.
echo.
pause
exit /b 1
