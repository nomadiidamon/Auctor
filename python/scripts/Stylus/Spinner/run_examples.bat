@echo off
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0..\..\..\tools\Stylus\Spinner\run_examples.py" %*
) else (
    python "%~dp0..\..\..\tools\Stylus\Spinner\run_examples.py" %*
)
set rc=%errorlevel%
pause
exit /b %rc%
