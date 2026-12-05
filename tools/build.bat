@echo off
rem Builds the RADMatrix Kodi repository into docs\ (see tools\build_repo.py).
rem Run after changing addon code or versions, then commit and push to GitHub.
setlocal
set "SCRIPT=%~dp0build_repo.py"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo Python 3 is needed to run this tool.
    echo Install it with:   winget install Python.Python.3.12
    pause
    exit /b 1
)
%PY% "%SCRIPT%" %*
if "%~1"=="" pause
endlocal
