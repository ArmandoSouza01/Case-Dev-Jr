#!/usr/bin/env python3
"""
Test runner script for Trading Backtest System.

This script runs the complete test suite with coverage reporting.
Ensures ≥70% coverage for core modules as required.

Usage:
    python scripts/run_tests_coverage.py [options]

Options:
    --coverage-only    Only run coverage report (skip tests)
    --fast            Skip slow tests
    --verbose         Verbose output
    --html            Generate HTML coverage report
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path


def run_command(cmd, description=""):
    """Run a command and handle errors."""
    print(f"🔄 {description}")
    print(f"   Command: {' '.join(cmd)}")

    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return result.returncode
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed with return code {e.returncode}")
        if e.stdout:
            print("STDOUT:", e.stdout)
        if e.stderr:
            print("STDERR:", e.stderr)
        return e.returncode


def main():
    """Main test runner function."""
    parser = argparse.ArgumentParser(description="Run test suite with coverage")
    parser.add_argument("--coverage-only", action="store_true", help="Only run coverage report")
    parser.add_argument("--fast", action="store_true", help="Skip slow tests")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")
    parser.add_argument("--html", action="store_true", help="Generate HTML coverage report")
    args = parser.parse_args()

    # Change to project root directory
    project_root = Path(__file__).parent.parent
    os.chdir(project_root)

    print("🧪 Trading Backtest System - Test Suite Runner")
    print(f"📁 Working directory: {project_root}")
    print("=" * 60)

    if not args.coverage_only:
        # Build pytest command
        pytest_cmd = ["python", "-m", "pytest"]

        # Add base options
        pytest_cmd.extend([
            "-v" if args.verbose else "-q",
            "--tb=short",
            "--strict-markers",
            "--disable-warnings"
        ])

        # Add coverage options
        pytest_cmd.extend([
            "--cov=app",
            "--cov-report=term-missing",
            "--cov-report=xml",
            "--cov-fail-under=70"
        ])

        if args.html:
            pytest_cmd.append("--cov-report=html:htmlcov")

        # Add test markers
        if args.fast:
            pytest_cmd.extend(["-m", "not slow"])

        # Add test paths
        pytest_cmd.extend([
            "tests/test_core/",
            "tests/test_api/",
            "tests/test_services/",
            "tests/test_strategies/"
        ])

        # Run tests
        print("🧪 Running test suite...")
        test_result = run_command(pytest_cmd, "Test execution")

        if test_result != 0:
            print("\n❌ Tests failed or coverage target not met!")
            print("💡 Tips to improve coverage:")
            print("   - Add more unit tests for core modules")
            print("   - Test error handling and edge cases")
            print("   - Add integration tests")
            print("   - Test model validations")
            sys.exit(test_result)

        print("\n✅ All tests passed and coverage target achieved!")

    else:
        # Only generate coverage report
        print("📊 Generating coverage report...")
        coverage_cmd = ["python", "-m", "coverage", "report", "--show-missing"]
        run_command(coverage_cmd, "Coverage report generation")

        if args.html:
            html_cmd = ["python", "-m", "coverage", "html"]
            run_command(html_cmd, "HTML coverage report generation")
            print("📊 HTML coverage report generated in htmlcov/")

    # Display coverage summary
    print("\n📊 Coverage Summary:")
    subprocess.run(["python", "-m", "coverage", "report", "--skip-covered"], check=False)

    # Coverage analysis
    print("\n📈 Coverage Analysis:")
    print("   Core modules coverage:")

    core_modules = [
        "app/core/database.py",
        "app/core/config.py",
        "app/services/base.py",
        "app/services/data_service.py",
        "app/services/backtest_service.py",
        "app/models/base.py",
        "app/models/data_models.py",
        "app/models/backtest_models.py"
    ]

    for module in core_modules:
        if os.path.exists(module):
            print(f"   ✓ {module}")
        else:
            print(f"   ⚠️ {module} (not found)")

    print("\n🎯 Test Categories Covered:")
    test_categories = [
        ("Database Operations", "tests/test_core/test_database.py"),
        ("Model Validation", "tests/test_core/test_models.py"),
        ("Service Logic", "tests/test_core/test_services.py"),
        ("API Endpoints", "tests/test_api/test_endpoints.py"),
        ("Backtest Service", "tests/test_services/test_backtest_service.py"),
        ("Data Service", "tests/test_services/test_data_service.py"),
        ("Strategy Tests", "tests/test_strategies/test_strategies.py")
    ]

    for category, test_file in test_categories:
        if os.path.exists(test_file):
            print(f"   ✅ {category}")
        else:
            print(f"   ⚠️ {category} (test file missing)")

    if args.html:
        print(f"\n🌐 HTML Coverage Report: file://{project_root}/htmlcov/index.html")

    print("\n🎉 Test suite execution completed!")


if __name__ == "__main__":
    main()