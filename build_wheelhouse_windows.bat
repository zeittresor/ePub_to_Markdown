@echo off
setlocal EnableExtensions
chcp 65001 >nul
echo ============================================================
echo   EPUB Markdown Viewer - build wheelhouse
echo ============================================================
if not exist wheelhouse mkdir wheelhouse
for %%P in ("py -3.12" "py -3.11" "py -3.10" "python") do (
    %%~P -m pip download -r requirements.txt -d wheelhouse
    if not errorlevel 1 goto :ok
)
echo [ERROR] Could not download dependencies. Check Python/pip and internet access.
exit /b 1
:ok
echo [OK] Wheelhouse complete: wheelhouse\
