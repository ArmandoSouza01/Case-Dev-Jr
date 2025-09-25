#!/usr/bin/env python3
"""
Test runner script for the Trading Backtest API.

This script provides different test execution modes:
- Unit tests only
- Integration tests only
- All tests
- Coverage report
- Performance tests
"""

import subprocess
import sys
import os
from pathlib import Path


def run_command(cmd: list[str], description: str) -> int:
    """Run a command and return the exit code."""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {' '.join(cmd)}")
    print(f"{'='*60}")

    result = subprocess.run(cmd, cwd=Path(__file__).parent)
    return result.returncode


def main():
    """Main test runner."""
    if len(sys.argv) < 2:
        print("Usage: python run_tests.py [unit|integration|all|coverage|performance|help]")
        sys.exit(1)

    test_type = sys.argv[1].lower()

    # Base pytest command
    base_cmd = ["python", "-m", "pytest"]

    if test_type == "unit":
        cmd = base_cmd + [
            "tests/test_services/",
            "tests/test_strategies/",
            "-m", "not integration and not slow",
            "-v"
        ]
        exit_code = run_command(cmd, "Unit Tests")

    elif test_type == "integration":
        cmd = base_cmd + [
            "tests/",
            "-m", "integration",
            "-v"
        ]
        exit_code = run_command(cmd, "Integration Tests")

    elif test_type == "api":
        cmd = base_cmd + [
            "tests/test_api/",
            "-v"
        ]
        exit_code = run_command(cmd, "API Tests")

    elif test_type == "performance" or test_type == "slow":
        cmd = base_cmd + [
            "tests/",
            "-m", "slow",
            "-v"
        ]
        exit_code = run_command(cmd, "Performance Tests")

    elif test_type == "coverage":
        cmd = base_cmd + [
            "tests/",
            "--cov=app",
            "--cov-report=html:htmlcov",
            "--cov-report=term-missing",
            "--cov-report=xml",
            "--cov-fail-under=70",
            "-v"
        ]
        exit_code = run_command(cmd, "Coverage Tests")

        if exit_code == 0:
            print(f"\n{'='*60}")
            print("Coverage report generated:")
            print("  - HTML: ./htmlcov/index.html")
            print("  - XML: ./coverage.xml")
            print(f"{'='*60}")
        else:
            # Even if tests failed, still attempt to generate coverage reports
            print("\n⚠️ Tests failed. Attempting to generate coverage reports anyway...")
            try:
                # Generate XML and HTML reports from .coverage data if available
                subprocess.run(["python", "-m", "coverage", "xml"], check=False)
                subprocess.run(["python", "-m", "coverage", "html"], check=False)
                print("Coverage reports generated (may be partial):")
                print("  - HTML: ./htmlcov/index.html")
                print("  - XML: ./coverage.xml")
            except Exception as e:
                print(f"Failed to generate coverage reports: {e}")

    elif test_type == "all":
        # Run all tests with coverage
        cmd = base_cmd + [
            "tests/",
            "--cov=app",
            "--cov-report=html:htmlcov",
            "--cov-report=term-missing",
            "--cov-fail-under=70",
            "-v"
        ]
        exit_code = run_command(cmd, "All Tests with Coverage")

    elif test_type == "quick":
        # Quick tests without slow ones
        cmd = base_cmd + [
            "tests/",
            "-m", "not slow",
            "-x",  # Stop on first failure
            "--tb=short"
        ]
        exit_code = run_command(cmd, "Quick Tests")

    elif test_type == "help":
        print("""
Available test commands:

    unit         - Run unit tests only (services, strategies)
    integration  - Run integration tests only
    api          - Run API endpoint tests only
    performance  - Run performance/slow tests only
    coverage     - Run all tests with coverage report
    all          - Run all tests with coverage
    quick        - Run quick tests (excluding slow ones)
    help         - Show this help message

Examples:
    python run_tests.py unit
    python run_tests.py coverage
    python run_tests.py all

Coverage reports will be generated in:
    - HTML: ./htmlcov/index.html
    - XML: ./coverage.xml

Test markers available:
    - integration: Integration tests
    - slow: Slow running tests
    - asyncio: Async tests
        """)
        exit_code = 0

    else:
        print(f"Unknown test type: {test_type}")
        print("Available options: unit, integration, api, performance, coverage, all, quick, help")
        exit_code = 1

    sys.exit(exit_code)


if __name__ == "__main__":
    main()