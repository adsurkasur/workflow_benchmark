@echo off
setlocal enabledelayedexpansion
title Workflow Benchmark Suite
pushd "%~dp0"

echo ============================================================
echo  WORKFLOW BENCHMARK SUITE - Starting...
echo ============================================================
echo.

:: Parse arguments
set MODE=
set EXTRA_ARGS=
:parse_args
if "%~1"=="" goto done_args
if /i "%~1"=="--mode" (
    set MODE=%~2
    set EXTRA_ARGS=%EXTRA_ARGS% --mode %~2
    shift
    shift
    goto parse_args
)
set EXTRA_ARGS=%EXTRA_ARGS% %~1
shift
goto parse_args
:done_args

:: Check Python availability
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.8+ and add it to PATH.
    pause
    exit /b 1
)

:: Create virtual environment if it doesn't exist
if not exist "venv\" (
    echo [SETUP] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo [SETUP] Virtual environment created.
) else (
    echo [SETUP] Virtual environment already exists.
)

:: Activate virtual environment
echo [SETUP] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo [ERROR] Failed to activate virtual environment.
    pause
    exit /b 1
)

:: Upgrade pip silently
echo [SETUP] Upgrading pip...
python -m pip install --upgrade pip --quiet

:: Install required packages
echo [SETUP] Installing core dependencies (this may take a few minutes)...
pip install numpy pandas scikit-learn psutil joblib --quiet
pip install xgboost --quiet 2>nul
if errorlevel 1 (
    echo [SETUP] xgboost not available - will be marked as SKIPPED.
) else (
    echo [SETUP] xgboost installed successfully.
)

:: Install optional AI dependencies
echo [SETUP] Installing optional AI dependencies...
pip install tiktoken --quiet 2>nul
if errorlevel 1 (
    echo [SETUP] tiktoken not available - AI tokenization benchmark will be skipped.
)
pip install sentence-transformers --quiet 2>nul
if errorlevel 1 (
    echo [SETUP] sentence-transformers not available - AI embedding benchmark will be skipped.
)
pip install onnxruntime --quiet 2>nul
if errorlevel 1 (
    echo [SETUP] onnxruntime not available - AI ONNX benchmark will be skipped.
)

:: Install optional browser dependencies
pip install playwright --quiet 2>nul
if errorlevel 1 (
    echo [SETUP] playwright not available - Browser benchmark will be skipped.
) else (
    echo [SETUP] Installing Playwright Chromium browser...
    python -m playwright install chromium --with-deps 2>nul
    if errorlevel 1 (
        echo [SETUP] Playwright browser install failed - Browser benchmark may be skipped.
    )
)

echo [SETUP] All dependencies installed.
echo.

:: Create history directories
if not exist "history\previous_runs\" mkdir "history\previous_runs"
if not exist "results\" mkdir "results"

echo.
echo ============================================================
echo  Running Benchmark Suite...
echo ============================================================
echo.

:: Run the benchmark using the new modular entry point
if exist "run.py" (
    python run.py %EXTRA_ARGS%
) else (
    :: Fallback to legacy runner
    python benchmark_runner.py
)

if errorlevel 1 (
    echo.
    echo [WARNING] Benchmark completed with some errors. Check workflow_benchmark.log for details.
) else (
    echo.
    echo [SUCCESS] Benchmark completed successfully.
)

echo.
echo ============================================================
echo  Output Files:
echo    workflow_benchmark.log
echo    workflow_benchmark.json
echo    workflow_benchmark_report.txt
echo    workflow_benchmark_report.md
echo ============================================================
echo.

:: Deactivate virtual environment
call venv\Scripts\deactivate.bat

popd

pause
