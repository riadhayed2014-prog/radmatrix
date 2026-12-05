@echo off
rem RADMatrix sites.json tool - see tools\sites_tool.py for all commands.
rem   sites.bat                      check all active sources (same as: sites.bat check)
rem   sites.bat check --disable-dead check, then switch off dead/parked/taken-over sources
rem   sites.bat set akwam https://example.org/   put a new address for one source
rem   sites.bat deploy               copy sites.json into Kodi on this PC
setlocal
set "SCRIPT=%~dp0sites_tool.py"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo Python 3 is needed to run this tool.
    echo Install it with:   winget install Python.Python.3.12
    echo or download it from https://www.python.org/downloads/
    pause
    exit /b 1
)
if "%~1"=="" (
    %PY% "%SCRIPT%" check
    pause
) else (
    %PY% "%SCRIPT%" %*
)
endlocal
