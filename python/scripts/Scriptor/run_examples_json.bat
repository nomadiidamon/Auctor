@echo off
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0..\..\tools\Scriptor\run_examples_json.py" %*
) else (
    python "%~dp0..\..\tools\Scriptor\run_examples_json.py" %*
)
set rc=%errorlevel%
pause
exit /b %rc%
