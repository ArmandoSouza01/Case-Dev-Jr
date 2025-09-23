#!/usr/bin/env python3
"""
Migration runner script.
"""
import os
import sys
import subprocess
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from app.core.config import settings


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
    """Main migration function."""
    print("🚀 Running database migrations...")
    print(f"📊 Environment: {settings.ENVIRONMENT}")
    print(f"🗄️  Database: {settings.POSTGRES_DB}")
    
    # Change to project root
    os.chdir(project_root)
    
    # Run Alembic migrations
    commands = [
        ("alembic upgrade head", "Applying migrations"),
        ("python scripts/seed_data.py", "Seeding initial data"),
    ]
    
    for command, description in commands:
        if not run_command(command, description):
            print("💥 Migration process failed!")
            sys.exit(1)
    
    print("🎉 All migrations completed successfully!")


if __name__ == "__main__":
    main()
