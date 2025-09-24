@echo off
REM Script to run tests via Docker with coverage reporting on Windows
REM Usage: scripts\run_tests_docker.bat [--html] [--verbose] [--fast]

echo 🧪 Running test suite via Docker...

REM Parse arguments
set HTML_REPORT=false
set VERBOSE=false
set FAST=false

:parse_args
if "%1"=="--html" (
    set HTML_REPORT=true
    shift
    goto :parse_args
)
if "%1"=="--verbose" (
    set VERBOSE=true
    shift
    goto :parse_args
)
if "%1"=="--fast" (
    set FAST=true
    shift
    goto :parse_args
)
if "%1"=="" goto :args_done
echo Unknown option: %1
echo Usage: %0 [--html] [--verbose] [--fast]
exit /b 1

:args_done

REM Check if container is running
docker-compose ps app | findstr "Up" >nul
if errorlevel 1 (
    echo ⚠️  app container is not running. Starting services...
    docker-compose up -d
    echo ⏳ Waiting for services to be ready...
    timeout /t 10 >nul
)

REM Build pytest command
set PYTEST_CMD=python -m pytest

REM Add verbosity
if "%VERBOSE%"=="true" (
    set PYTEST_CMD=%PYTEST_CMD% -v
) else (
    set PYTEST_CMD=%PYTEST_CMD% -q
)

REM Add coverage options
set PYTEST_CMD=%PYTEST_CMD% --cov=app --cov-report=term-missing --cov-report=xml --cov-fail-under=70

if "%HTML_REPORT%"=="true" (
    set PYTEST_CMD=%PYTEST_CMD% --cov-report=html:htmlcov
)

REM Add test filtering
if "%FAST%"=="true" (
    set PYTEST_CMD=%PYTEST_CMD% -m "not slow"
)

REM Add standard options
set PYTEST_CMD=%PYTEST_CMD% --tb=short --strict-markers --disable-warnings

REM Add test paths
set PYTEST_CMD=%PYTEST_CMD% tests/

echo 🔄 Running: %PYTEST_CMD%

REM Run tests in container
docker-compose exec app bash -c "%PYTEST_CMD%"

REM Check exit code
if errorlevel 1 (
    echo ❌ Tests failed or coverage target not met!
    echo.
    echo 💡 Tips to improve coverage:
    echo    - Add more unit tests for core modules
    echo    - Test error handling and edge cases
    echo    - Add integration tests
    echo    - Test model validations
    pause
    exit /b 1
)

echo ✅ All tests passed and coverage target achieved!

if "%HTML_REPORT%"=="true" (
    echo 📊 HTML coverage report generated in htmlcov/
    echo    View it by opening htmlcov/index.html in your browser
)

echo.
echo 📋 Test Summary:
echo    ✅ Core module tests
echo    ✅ API endpoint tests
echo    ✅ Service layer tests
echo    ✅ Model validation tests
echo    ✅ ≥70%% coverage target met

pause