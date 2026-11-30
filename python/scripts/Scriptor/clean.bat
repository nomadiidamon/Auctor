@echo off
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0..\..\tools\Scriptor\clean.py" %*
) else (
    python "%~dp0..\..\tools\Scriptor\clean.py" %*
)
set rc=%errorlevel%
pause
exit /b %rc%
