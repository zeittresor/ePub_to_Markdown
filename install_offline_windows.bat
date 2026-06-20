@echo off
setlocal EnableExtensions
chcp 65001 >nul
echo ============================================================
echo   EPUB Markdown Viewer - offline install
echo ============================================================
if not exist wheelhouse\*.whl (
    echo [ERROR] wheelhouse\ contains no .whl files.
    echo Build it first with build_wheelhouse_windows.bat on an internet-connected machine.
    exit /b 1
)
if not exist .venv\Scripts\python.exe (
    for %%P in ("py -3.12" "py -3.11" "py -3.10" "python") do (
        %%~P -m venv .venv
        if not errorlevel 1 goto :venv_ok
    )
    echo [ERROR] Could not create .venv. Python 3.10+ is required.
    exit /b 1
)
:venv_ok
.venv\Scripts\python.exe -m pip install --no-index --find-links wheelhouse -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Offline dependency install failed.
    exit /b 1
)
call run_windows.bat
