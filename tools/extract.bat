@echo off
setlocal EnableDelayedExpansion

set "PATTERN=raw_*.log"

echo Looking for files matching: %PATTERN%
echo.

if not exist "%PATTERN%" (
    echo No files found matching %PATTERN%
    pause
    exit /b 1
)

for %%F in (%PATTERN%) do (
    set "base=%%~nF"
    set "suffix=!base!"

    REM strip leading raw_
    if /I "!suffix:~0,4!"=="raw_" (
        set "suffix=!suffix:~4!"
    )

    set "out=dmamon_!suffix!.log"

    echo Processing %%F ...
    powershell -Command "Get-Content '%%F' | Select-String '^DMAMON ' | ForEach-Object { $_.Line } | Set-Content '!out!'"

    echo Saved:
    echo   !out!
    echo.
)

echo Done.
pause