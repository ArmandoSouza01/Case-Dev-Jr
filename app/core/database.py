"""
Database configuration and connection management.
"""
import asyncio
from typing import AsyncGenerator
from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import sessionmaker
import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


def get_database_url() -> str:
    """Get the database URL from settings."""
    return str(settings.DATABASE_URL)


class DatabaseManager:
    """Database manager for health checks and operations."""

    def __init__(self):
        self.logger = logger

# Import Base from models
from app.models.base import Base

# Metadata for migrations
metadata = Base.metadata

# Sync engine for migrations and initial setup
sync_engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_size=10,
    max_overflow=20,
    echo=settings.DEBUG,
)

# Async engine for application use
from sqlalchemy.pool import QueuePool
async_database_url = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
engine = create_async_engine(
    async_database_url,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_size=10,
    max_overflow=20,
    # Use QueuePool instead of NullPool for better async support
    poolclass=QueuePool,
    echo=settings.DEBUG,
)

# Session makers
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=sync_engine,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency to get async database session.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error("Database session error", exc_info=e)
            raise
        finally:
            await session.close()


def get_sync_session():
    """
    Dependency to get sync database session.
    """
    session = SessionLocal()
    try:
        yield session
    except Exception as e:
        session.rollback()
        logger.error("Database session error", exc_info=e)
        raise
    finally:
        session.close()


async def create_tables():
    """
    Create all database tables.
    """
    try:
        # Import all models to ensure they are registered
        from app.models import (
            data_models, backtest_models, job_models
        )

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error("Failed to create database tables", exc_info=e)
        raise


async def drop_tables():
    """
    Drop all database tables. Use with caution!
    """
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        
        logger.info("Database tables dropped successfully")
    except Exception as e:
        logger.error("Failed to drop database tables", exc_info=e)
        raise


async def check_database_connection():
    """
    Check if database connection is working.
    """
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        logger.info("Database connection successful")
        return True
    except Exception as e:
        logger.error("Database connection failed", exc_info=e)
        return False


class DatabaseManager:
    """
    Database manager for handling connections and transactions.
    """
    
    def __init__(self):
        self.engine = engine
        self.session_maker = AsyncSessionLocal
    
    async def health_check(self) -> bool:
        """
        Perform database health check.
        """
        return await check_database_connection()
    
    async def execute_raw_query(self, query: str, params: dict = None):
        """
        Execute raw SQL query.
        """
        async with AsyncSessionLocal() as session:
            stmt = text(query) if isinstance(query, str) else query
            result = await session.execute(stmt, params or {})
            await session.commit()
            return result
    
    async def get_table_info(self, table_name: str):
        """
        Get information about a specific table.
        """
        query = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_name = :table_name
        ORDER BY ordinal_position;
        """
        return await self.execute_raw_query(query, {"table_name": table_name})
    
    async def get_database_stats(self):
        """
        Get database statistics.
        """
        stats_query = """
        SELECT 
            schemaname,
            tablename,
            attname,
            n_distinct,
            correlation
        FROM pg_stats
        WHERE schemaname = 'public'
        ORDER BY tablename, attname;
        """
        return await self.execute_raw_query(stats_query)


# Global database manager instance
db_manager = DatabaseManager()


# Context manager for database transactions
class DatabaseTransaction:
    """
    Context manager for database transactions.
    """
    
    def __init__(self, session: AsyncSession = None):
        self.session = session
        self.should_close = session is None
    
    async def __aenter__(self):
        if self.session is None:
            self.session = AsyncSessionLocal()
        return self.session
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            await self.session.rollback()
        else:
            await self.session.commit()
        
        if self.should_close:
            await self.session.close()


# Utility functions
async def init_database():
    """
    Initialize database with required data.
    """
    logger.info("Initializing database...")
    
    # Create tables
    await create_tables()
    
    # Add any initial data here
    async with DatabaseTransaction() as session:
        # Example: Create default configurations
        pass
    
    logger.info("Database initialization completed")


if __name__ == "__main__":
    # For testing database connection
    asyncio.run(check_database_connection())
