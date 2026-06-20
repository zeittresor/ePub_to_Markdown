@echo off
setlocal EnableExtensions
chcp 65001 >nul
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] .venv not found. Run install_windows.bat first.
    pause
    exit /b 1
)
set "PYTHONPATH=%CD%\src;%PYTHONPATH%"
".venv\Scripts\python.exe" -m epub_markdown_viewer
if errorlevel 1 (
    echo.
    echo [ERROR] App exited with an error.
    pause
)
