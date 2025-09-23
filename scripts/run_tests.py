#!/usr/bin/env python3
"""
Test runner script with coverage reporting.
"""
import os
import sys
import subprocess
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))


def run_command(command, description):
    """Run a shell command and handle errors."""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        if e.stdout:
            print("STDOUT:", e.stdout)
        if e.stderr:
            print("STDERR:", e.stderr)
        return False


def main():
    """Main test runner function."""
    print("🧪 Running automated tests...")
    
    # Change to project root
    os.chdir(project_root)
    
    # Install test dependencies
    test_deps = [
        "pytest==7.4.3",
        "pytest-asyncio==0.21.1",
        "pytest-cov==4.1.0",
        "httpx==0.25.2",
        "pytest-mock==3.12.0"
    ]
    
    print("📦 Installing test dependencies...")
    for dep in test_deps:
        if not run_command(f"pip install {dep}", f"Installing {dep}"):
            print("⚠️ Failed to install test dependencies, continuing anyway...")
            break
    
    # Run tests with coverage
    test_commands = [
        ("pytest tests/ -v --tb=short", "Running unit tests"),
        ("pytest tests/ --cov=app --cov-report=html --cov-report=term-missing", "Running tests with coverage"),
    ]
    
    success = True
    for command, description in test_commands:
        if not run_command(command, description):
            success = False
            break
    
    if success:
        print("🎉 All tests completed successfully!")
        print("📊 Coverage report generated in htmlcov/index.html")
        
        # Try to show coverage summary
        if os.path.exists("htmlcov/index.html"):
            print("🌐 Open htmlcov/index.html in your browser to view detailed coverage report")
    else:
        print("💥 Some tests failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
