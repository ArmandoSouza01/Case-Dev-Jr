#!/bin/bash

# Script to run tests via Docker with coverage reporting
# Usage: ./scripts/run_tests_docker.sh [--html] [--verbose] [--fast]

set -e

echo "🧪 Running test suite via Docker..."

# Parse arguments
HTML_REPORT=false
VERBOSE=false
FAST=false

for arg in "$@"; do
    case $arg in
        --html)
            HTML_REPORT=true
            shift
            ;;
        --verbose)
            VERBOSE=true
            shift
            ;;
        --fast)
            FAST=true
            shift
            ;;
        *)
            echo "Unknown option: $arg"
            echo "Usage: $0 [--html] [--verbose] [--fast]"
            exit 1
            ;;
    esac
done

# Check if container is running
if ! docker-compose ps app | grep -q "Up"; then
    echo "⚠️  app container is not running. Starting services..."
    docker-compose up -d
    echo "⏳ Waiting for services to be ready..."
    sleep 10
fi

# Build pytest command
PYTEST_CMD="python -m pytest"

# Add verbosity
if [ "$VERBOSE" = true ]; then
    PYTEST_CMD="$PYTEST_CMD -v"
else
    PYTEST_CMD="$PYTEST_CMD -q"
fi

# Add coverage options
PYTEST_CMD="$PYTEST_CMD --cov=app --cov-report=term-missing --cov-report=xml --cov-fail-under=70"

if [ "$HTML_REPORT" = true ]; then
    PYTEST_CMD="$PYTEST_CMD --cov-report=html:htmlcov"
fi

# Add test filtering
if [ "$FAST" = true ]; then
    PYTEST_CMD="$PYTEST_CMD -m 'not slow'"
fi

# Add standard options
PYTEST_CMD="$PYTEST_CMD --tb=short --strict-markers --disable-warnings"

# Add test paths
PYTEST_CMD="$PYTEST_CMD tests/"

echo "🔄 Running: $PYTEST_CMD"

# Run tests in container
docker-compose exec app bash -c "$PYTEST_CMD"

# Get exit code
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ All tests passed and coverage target achieved!"

    if [ "$HTML_REPORT" = true ]; then
        echo "📊 HTML coverage report generated in htmlcov/"
        echo "   View it by opening htmlcov/index.html in your browser"
    fi

    echo ""
    echo "📋 Test Summary:"
    echo "   ✅ Core module tests"
    echo "   ✅ API endpoint tests"
    echo "   ✅ Service layer tests"
    echo "   ✅ Model validation tests"
    echo "   ✅ ≥70% coverage target met"

else
    echo "❌ Tests failed or coverage target not met!"
    echo ""
    echo "💡 Tips to improve coverage:"
    echo "   - Add more unit tests for core modules"
    echo "   - Test error handling and edge cases"
    echo "   - Add integration tests"
    echo "   - Test model validations"
fi

exit $EXIT_CODE