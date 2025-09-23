#!/usr/bin/env python3
"""
Database migration script for Trading Backtest API.
"""
import asyncio
import sys
import os
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from alembic.config import Config
from alembic import command
from app.core.config import settings
from app.core.database import check_database_connection
from app.utils.logging import get_logger

logger = get_logger(__name__)


def get_alembic_config():
    """Get Alembic configuration."""
    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", settings.DATABASE_URL)
    return alembic_cfg


async def check_db_connection():
    """Check database connection before running migrations."""
    logger.info("Checking database connection...")
    
    if not await check_database_connection():
        logger.error("Database connection failed. Please check your configuration.")
        return False
    
    logger.info("Database connection successful")
    return True


def run_migrations():
    """Run all pending migrations."""
    try:
        logger.info("Starting database migrations...")
        
        alembic_cfg = get_alembic_config()
        
        # Run migrations
        command.upgrade(alembic_cfg, "head")
        
        logger.info("Database migrations completed successfully")
        return True
        
    except Exception as e:
        logger.error("Migration failed", exc_info=e)
        return False


def create_migration(message: str):
    """Create a new migration."""
    try:
        logger.info(f"Creating new migration: {message}")
        
        alembic_cfg = get_alembic_config()
        
        # Create migration
        command.revision(alembic_cfg, message=message, autogenerate=True)
        
        logger.info("Migration created successfully")
        return True
        
    except Exception as e:
        logger.error("Failed to create migration", exc_info=e)
        return False


def show_current_revision():
    """Show current database revision."""
    try:
        alembic_cfg = get_alembic_config()
        command.current(alembic_cfg)
        return True
        
    except Exception as e:
        logger.error("Failed to show current revision", exc_info=e)
        return False


def show_migration_history():
    """Show migration history."""
    try:
        alembic_cfg = get_alembic_config()
        command.history(alembic_cfg)
        return True
        
    except Exception as e:
        logger.error("Failed to show migration history", exc_info=e)
        return False


def downgrade_migration(revision: str = "-1"):
    """Downgrade to a specific revision."""
    try:
        logger.info(f"Downgrading to revision: {revision}")
        
        alembic_cfg = get_alembic_config()
        command.downgrade(alembic_cfg, revision)
        
        logger.info("Downgrade completed successfully")
        return True
        
    except Exception as e:
        logger.error("Downgrade failed", exc_info=e)
        return False


async def main():
    """Main function."""
    if len(sys.argv) < 2:
        print("Usage: python migrate.py <command> [args]")
        print("Commands:")
        print("  upgrade          - Run all pending migrations")
        print("  create <message> - Create a new migration")
        print("  current          - Show current revision")
        print("  history          - Show migration history")
        print("  downgrade [rev]  - Downgrade to revision (default: -1)")
        print("  check            - Check database connection")
        return
    
    command_name = sys.argv[1]
    
    if command_name == "check":
        success = await check_db_connection()
        sys.exit(0 if success else 1)
    
    elif command_name == "upgrade":
        # Check connection first
        if not await check_db_connection():
            sys.exit(1)
        
        success = run_migrations()
        sys.exit(0 if success else 1)
    
    elif command_name == "create":
        if len(sys.argv) < 3:
            print("Error: Migration message required")
            print("Usage: python migrate.py create <message>")
            sys.exit(1)
        
        message = " ".join(sys.argv[2:])
        success = create_migration(message)
        sys.exit(0 if success else 1)
    
    elif command_name == "current":
        success = show_current_revision()
        sys.exit(0 if success else 1)
    
    elif command_name == "history":
        success = show_migration_history()
        sys.exit(0 if success else 1)
    
    elif command_name == "downgrade":
        revision = sys.argv[2] if len(sys.argv) > 2 else "-1"
        success = downgrade_migration(revision)
        sys.exit(0 if success else 1)
    
    else:
        print(f"Unknown command: {command_name}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
