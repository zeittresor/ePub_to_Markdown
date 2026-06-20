@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul

set "APP_NAME=EPUB Markdown Viewer"
set "VENV_DIR=.venv"
set "REQ=requirements.txt"
set "WHEELHOUSE=wheelhouse"
set "PYTHON_EXE="
set "UV_CACHE_DIR="
set "DEFAULT_DEPOT="

call :banner "EPUB Markdown Viewer - install / repair"
call :info "This installer creates a project-local .venv and prefers uv when available."
call :info "If wheelhouse\ contains packages, they will be used before online downloads."

echo.
call :info "Optional shared Python depot/cache path."
for /f "tokens=*" %%D in ('python scripts\suggest_depot_path.py 2^>nul') do set "DEFAULT_DEPOT=%%D"
if defined DEFAULT_DEPOT (
    call :info "Suggested cache/depot location: !DEFAULT_DEPOT!"
)
call :info "Press ENTER to use default cache locations, or type a path to keep large caches away from C:."
set /p DEPOT_PATH=Depot/cache path [optional]: 
if not "%DEPOT_PATH%"=="" (
    if not exist "%DEPOT_PATH%" mkdir "%DEPOT_PATH%"
    if not exist "%DEPOT_PATH%\uv_cache" mkdir "%DEPOT_PATH%\uv_cache"
    if not exist "%DEPOT_PATH%\pip_cache" mkdir "%DEPOT_PATH%\pip_cache"
    set "UV_CACHE_DIR=%DEPOT_PATH%\uv_cache"
    set "PIP_CACHE_DIR=%DEPOT_PATH%\pip_cache"
    call :ok "Using shared depot/cache: %DEPOT_PATH%"
)

call :find_python
if not defined PYTHON_EXE goto :fail_no_python

if not exist "%VENV_DIR%\Scripts\python.exe" (
    call :step "Creating virtual environment"
    %PYTHON_EXE% -m venv "%VENV_DIR%"
    if errorlevel 1 goto :fail
) else (
    call :ok "Existing .venv found"
)

set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "VENV_PIP=%VENV_DIR%\Scripts\pip.exe"

call :step "Upgrading installer tools"
"%VENV_PY%" -m pip install --upgrade pip setuptools wheel
if errorlevel 1 goto :fail

where uv >nul 2>nul
if errorlevel 1 (
    call :warn "uv was not found. Falling back to pip."
    goto :install_pip
) else (
    call :step "Installing dependencies with uv"
    if exist "%WHEELHOUSE%\*.whl" (
        call :info "Wheelhouse detected. Installing from local wheelhouse first."
        uv pip install --python "%VENV_PY%" --find-links "%WHEELHOUSE%" -r "%REQ%"
    ) else (
        uv pip install --python "%VENV_PY%" -r "%REQ%"
    )
    if errorlevel 1 (
        call :warn "uv install failed. Trying pip fallback."
        goto :install_pip
    )
    goto :install_local_app
)

:install_pip
call :step "Installing dependencies with pip"
if exist "%WHEELHOUSE%\*.whl" (
    "%VENV_PIP%" install --find-links "%WHEELHOUSE%" -r "%REQ%"
) else (
    "%VENV_PIP%" install -r "%REQ%"
)
if errorlevel 1 goto :fail

:install_local_app
call :step "Registering local source package"
"%VENV_PY%" -m pip install -e . --no-deps
if errorlevel 1 call :warn "Editable package registration failed; run_windows.bat will still use PYTHONPATH=src."

goto :start_app

:start_app
call :ok "Installation completed"
call :info "Starting app in 10 seconds. Press CTRL+C to cancel."
timeout /t 10 /nobreak >nul
call run_windows.bat
goto :eof

:find_python
for %%P in ("py -3.12" "py -3.11" "py -3.10" "python") do (
    for /f "tokens=*" %%A in ('%%~P -c "import sys; print(sys.executable)" 2^>nul') do (
        set "PYTHON_EXE=%%~P"
        call :ok "Using Python via: %%~P"
        exit /b 0
    )
)
exit /b 1

:banner
echo ============================================================
call :color Cyan "  %~1"
echo ============================================================
exit /b 0
:step
echo.
call :color Blue "[STEP] %~1"
exit /b 0
:info
call :color Gray "[INFO] %~1"
exit /b 0
:ok
call :color Green "[OK] %~1"
exit /b 0
:warn
call :color Yellow "[WARN] %~1"
exit /b 0
:color
powershell -NoProfile -ExecutionPolicy Bypass -Command "Write-Host '%~2' -ForegroundColor %~1" 2>nul
if errorlevel 1 echo %~2
exit /b 0
:fail_no_python
echo [ERROR] Python 3.10+ was not found. Install Python first.
exit /b 1
:fail
echo [ERROR] Installation failed.
exit /b 1
