@echo off
setlocal EnableDelayedExpansion

set "PY=python"
set "ANALYZER=dma_analyzer.py"

for %%F in (dmamon_*.log) do (
    set "base=%%~nF"
    set "suffix=!base!"

    REM strip leading "dma_"
    if /I "!base:~0,4!"=="dma_" (
        set "suffix=!base:~4!"
    )

    echo.
    echo Processing %%F ...

    %PY% "%ANALYZER%" "%%F"

    if errorlevel 1 (
        echo ERROR: analyzer failed on %%F
    ) else (
        if exist "analyzer_results_!suffix!.csv" del /f /q "analyzer_results_!suffix!.csv"
        if exist "analyzer_report_!suffix!.txt" del /f /q "analyzer_report_!suffix!.txt"

        if exist "analyzer_results.csv" ren "analyzer_results.csv" "analyzer_results_!suffix!.csv"
        if exist "analyzer_report.txt" ren "analyzer_report.txt" "analyzer_report_!suffix!.txt"

        echo Saved:
        echo   analyzer_results_!suffix!.csv
        echo   analyzer_report_!suffix!.txt
    )
)

echo.
echo Done.
pause