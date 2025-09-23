"""
Pytest configuration and fixtures.
"""
import pytest
import asyncio
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.models.base import Base
from app.core.config import settings


# Test database URL (in-memory SQLite)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
        echo=False,
    )
    
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # Clean up
    await engine.dispose()


@pytest.fixture(scope="session")
async def test_session_maker(test_engine):
    """Create test session maker."""
    return async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


@pytest.fixture
async def test_session(test_session_maker) -> AsyncGenerator[AsyncSession, None]:
    """Create test database session."""
    async with test_session_maker() as session:
        yield session
        await session.rollback()


@pytest.fixture
def override_get_session(test_session):
    """Override the get_session dependency."""
    async def _override_get_session():
        yield test_session
    
    return _override_get_session


# Mock settings for testing
@pytest.fixture
def test_settings():
    """Test settings."""
    return {
        "ENVIRONMENT": "test",
        "DEBUG": True,
        "DATABASE_URL": TEST_DATABASE_URL,
        "SECRET_KEY": "test-secret-key",
        "LOG_LEVEL": "DEBUG",
        "DEFAULT_CASH": 100000.0,
        "DEFAULT_COMMISSION": 0.001,
    }


# Common test data
@pytest.fixture
def sample_symbol_data():
    """Sample symbol data."""
    return {
        "ticker": "TEST.SA",
        "name": "Test Company",
        "sector": "Technology",
        "currency": "BRL",
        "is_active": True
    }


@pytest.fixture
def sample_backtest_data():
    """Sample backtest data."""
    return {
        "name": "Test Backtest",
        "description": "Test strategy backtest",
        "strategy_name": "sma_crossover",
        "symbols": ["TEST.SA"],
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "initial_cash": 100000.0,
        "commission": 0.001,
        "parameters": {
            "fast_period": 10,
            "slow_period": 20
        }
    }


# Pytest configuration
def pytest_configure(config):
    """Configure pytest."""
    config.addinivalue_line(
        "markers", "asyncio: mark test as async"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
