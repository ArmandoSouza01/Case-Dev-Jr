"""
Pytest configuration and fixtures.
"""
import pytest
import pytest_asyncio
import asyncio
from typing import AsyncGenerator
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
from unittest.mock import Mock, patch
import pandas as pd

from app.main import app
from app.models.base import Base
from app.core.config import settings
from app.core.database import get_async_session
from app.jobs.scheduler import job_scheduler


# Test database URL (match docker-compose PostgreSQL service)
TEST_DATABASE_URL = "postgresql+asyncpg://postgres:postgres123@postgres:5432/trading_backtest"


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Create test database engine and ensure tables exist."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
    )

    # Ensure all models are imported and tables are reset to a clean state
    from app.models import data_models, backtest_models, job_models  # noqa: F401
    async with engine.begin() as conn:
        # Drop then create to ensure empty DB for tests
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # Clean up
    await engine.dispose()


@pytest.fixture(scope="session")
def test_session_maker(test_engine):
    """Create test session maker."""
    return async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


@pytest_asyncio.fixture
async def test_session(test_session_maker) -> AsyncGenerator[AsyncSession, None]:
    """Create test database session."""
    async with test_session_maker() as session:
        try:
            # Clear all tables before each test
            from sqlalchemy import text
            try:
                # Delete in correct order to avoid foreign key constraints
                await session.execute(text("DELETE FROM trades"))
                await session.execute(text("DELETE FROM daily_positions"))
                await session.execute(text("DELETE FROM metrics"))
                await session.execute(text("DELETE FROM backtests"))
                await session.execute(text("DELETE FROM prices"))
                await session.execute(text("DELETE FROM symbols"))
            except Exception:
                # If any table doesn't exist, just continue
                pass
            await session.commit()

            yield session
        finally:
            await session.rollback()
            await session.close()


@pytest.fixture
def override_get_session(test_session_maker):
    """Override get_async_session dependency to yield a fresh session from the
    test session maker. This creates sessions in the app's thread/event loop
    (when TestClient runs the app) and avoids 'Future attached to a different
    loop' errors caused by handing pytest-created sessions into the app.
    """
    async def _override_get_session():
        async with test_session_maker() as session:
            yield session

    return _override_get_session


@pytest_asyncio.fixture
async def test_app(override_get_session):
    """Create test app with overridden dependencies."""
    app.dependency_overrides[get_async_session] = override_get_session
    yield app
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def client(test_session):
    """Create test client."""
    async def _override_get_session():
        yield test_session

    app.dependency_overrides[get_async_session] = _override_get_session

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def test_client(test_session):
    """Create test client using TestClient for synchronous tests."""
    from starlette.testclient import TestClient

    def _override_get_session():
        return test_session

    app.dependency_overrides[get_async_session] = _override_get_session

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()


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
def mock_price_data():
    """Mock price data for testing."""
    from datetime import datetime, timedelta
    from decimal import Decimal

    # Generate 60 days of price data to ensure enough for backtrader indicators
    data = []
    start_date = datetime(2023, 1, 1)
    base_price = Decimal("150.00")

    for i in range(60):
        date = start_date + timedelta(days=i)
        # Simulate some price movement
        price_change = Decimal(str((i % 10 - 5) * 0.5))  # Simple oscillation
        current_price = base_price + price_change

        data.append({
            "date": date,
            "open": current_price,
            "high": current_price + Decimal("2.00"),
            "low": current_price - Decimal("2.00"),
            "close": current_price + Decimal(str((i % 3 - 1) * 0.5)),
            "volume": 1000000 + (i * 10000)
        })

    return data


@pytest.fixture
def mock_yfinance():
    """Mock yfinance calls to prevent API rate limiting."""
    with patch('app.services.data_service.yf') as mock_yf:
        # Create mock ticker
        mock_ticker = Mock()
        mock_yf.Ticker.return_value = mock_ticker

        # Create mock price data
        dates = pd.date_range('2023-01-01', periods=60, freq='D')
        mock_data = pd.DataFrame({
            'Open': [150.0 + (i % 10) for i in range(60)],
            'High': [155.0 + (i % 10) for i in range(60)],
            'Low': [145.0 + (i % 10) for i in range(60)],
            'Close': [152.0 + (i % 10) for i in range(60)],
            'Volume': [1000000 + i * 10000 for i in range(60)]
        }, index=dates)

        mock_ticker.history.return_value = mock_data

        # Mock ticker info
        mock_ticker.info = {
            'longName': 'Test Company Inc',
            'sector': 'Technology',
            'currency': 'USD',
            'exchange': 'NASDAQ'
        }

        yield mock_yf


@pytest.fixture(autouse=True)
def mock_yahoo_requests():
    """Auto-mock Yahoo Finance requests to prevent 429 errors."""
    with patch('requests.get') as mock_get:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'quoteSummary': {
                'result': [{
                    'summaryProfile': {'sector': 'Technology'},
                    'quoteType': {'longName': 'Test Company', 'currency': 'USD'},
                    'financialData': {'currentPrice': 150.0}
                }]
            }
        }
        mock_get.return_value = mock_response
        yield mock_get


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



@pytest.fixture(autouse=True)
def disable_scheduler_during_tests(monkeypatch):
    """Autouse fixture: monkeypatch job_scheduler.start/stop to no-op during tests.

    This prevents the AsyncIOScheduler from being started in the application's
    lifespan during TestClient or AsyncClient runs, which can cause event-loop
    conflicts in pytest.
    """
    async def _noop(*args, **kwargs):
        return None

    monkeypatch.setattr(job_scheduler, 'start', _noop)
    monkeypatch.setattr(job_scheduler, 'stop', _noop)
    yield
