@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0python.exe" (
    "%~dp0python.exe" -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>&1
    if not errorlevel 1 goto portable
)
where py >nul 2>&1
if not errorlevel 1 (
    py -3 -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>&1
    if not errorlevel 1 goto launcher
)
where python >nul 2>&1
if not errorlevel 1 (
    python -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>&1
    if not errorlevel 1 goto python
)
echo Python 3.11 or later is required. Download from https://www.python.org/downloads/
echo Node.js and pip packages are not required.
pause
exit /b 1
:portable
"%~dp0python.exe" app.py --open %*
goto done
:launcher
py -3 app.py --open %*
goto done
:python
python app.py --open %*
:done
set "DOKO_EXIT=%errorlevel%"
if not "%DOKO_EXIT%"=="0" pause
exit /b %DOKO_EXIT%
