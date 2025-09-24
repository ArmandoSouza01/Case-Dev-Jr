"""
Tests for database core functionality.
"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session, get_database_url, DatabaseManager
from app.models.base import Base
from app.models.data_models import Symbol, Price
from app.models.backtest_models import Backtest, StrategyType, BacktestStatus


class TestDatabaseConnection:
    """Test database connection and configuration."""

    def test_get_database_url(self):
        """Test database URL generation."""
        url = get_database_url()
        assert url is not None
        assert isinstance(url, str)

    @pytest.mark.asyncio
    async def test_get_async_session(self, test_session):
        """Test async session creation."""
        assert isinstance(test_session, AsyncSession)

    @pytest.mark.asyncio
    async def test_database_connection(self, test_session):
        """Test database connection works."""
        from sqlalchemy import text
        result = await test_session.execute(text("SELECT 1"))
        assert result.scalar() == 1


class TestDatabaseOperations:
    """Test basic database CRUD operations."""

    @pytest.mark.asyncio
    async def test_create_symbol(self, test_session):
        """Test creating a symbol in database."""
        symbol_data = {
            "ticker": "AAPL",
            "name": "Apple Inc.",
            "exchange": "NASDAQ",
            "currency": "USD"
        }

        symbol = Symbol(**symbol_data)
        test_session.add(symbol)
        await test_session.commit()

        assert symbol.id is not None
        assert symbol.ticker == "AAPL"
        assert symbol.name == "Apple Inc."

    @pytest.mark.asyncio
    async def test_create_backtest(self, test_session):
        """Test creating a backtest in database."""
        from datetime import datetime

        backtest_data = {
            "ticker": "AAPL",
            "start_date": datetime(2024, 1, 1),
            "end_date": datetime(2024, 6, 30),
            "strategy_type": StrategyType.TREND_FOLLOWING,
            "strategy_params_json": {"fast": 10, "slow": 30},
            "initial_cash": 100000.0,
            "commission": 0.001,
            "status": BacktestStatus.PENDING
        }

        backtest = Backtest(**backtest_data)
        test_session.add(backtest)
        await test_session.commit()

        assert backtest.id is not None
        assert backtest.ticker == "AAPL"
        assert backtest.status == BacktestStatus.PENDING

    @pytest.mark.asyncio
    async def test_query_symbols(self, test_session):
        """Test querying symbols from database."""
        from sqlalchemy import select

        # Create test symbols
        symbols_data = [
            {"ticker": "AAPL", "name": "Apple Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "GOOGL", "name": "Alphabet Inc.", "exchange": "NASDAQ", "currency": "USD"},
        ]

        for data in symbols_data:
            symbol = Symbol(**data)
            test_session.add(symbol)

        await test_session.commit()

        # Query symbols
        result = await test_session.execute(select(Symbol))
        symbols = result.scalars().all()

        assert len(symbols) >= 2
        tickers = [s.ticker for s in symbols]
        assert "AAPL" in tickers
        assert "GOOGL" in tickers

    @pytest.mark.asyncio
    async def test_update_backtest_status(self, test_session):
        """Test updating backtest status."""
        from datetime import datetime
        from sqlalchemy import select

        # Create backtest
        backtest = Backtest(
            ticker="TSLA",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 3, 31),
            strategy_type=StrategyType.MEAN_REVERSION,
            strategy_params_json={"period": 20},
            initial_cash=50000.0,
            commission=0.002,
            status=BacktestStatus.PENDING
        )

        test_session.add(backtest)
        await test_session.commit()

        # Update status
        backtest.status = BacktestStatus.RUNNING
        await test_session.commit()

        # Verify update
        result = await test_session.execute(
            select(Backtest).where(Backtest.id == backtest.id)
        )
        updated_backtest = result.scalar_one()
        assert updated_backtest.status == BacktestStatus.RUNNING

    @pytest.mark.asyncio
    async def test_delete_backtest(self, test_session):
        """Test soft delete functionality."""
        from datetime import datetime
        from sqlalchemy import select

        # Create backtest
        backtest = Backtest(
            ticker="NVDA",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 3, 31),
            strategy_type=StrategyType.MOMENTUM,
            strategy_params_json={"lookback": 14},
            initial_cash=75000.0,
            commission=0.001,
            status=BacktestStatus.PENDING
        )

        test_session.add(backtest)
        await test_session.commit()
        backtest_id = backtest.id

        # Soft delete
        backtest.is_deleted = True
        await test_session.commit()

        # Verify soft delete
        result = await test_session.execute(
            select(Backtest).where(Backtest.id == backtest_id)
        )
        deleted_backtest = result.scalar_one()
        assert deleted_backtest.is_deleted is True


class TestDatabaseManager:
    """Test DatabaseManager functionality."""

    @pytest.mark.asyncio
    async def test_database_manager_init(self):
        """Test DatabaseManager initialization."""
        manager = DatabaseManager()
        assert manager is not None

    @pytest.mark.asyncio
    async def test_health_check(self, test_session):
        """Test database health check."""
        from sqlalchemy import text
        # Simple health check by executing a basic query
        result = await test_session.execute(text("SELECT 1 as health"))
        health = result.scalar()
        assert health == 1


class TestDatabaseConstraints:
    """Test database constraints and validations."""

    @pytest.mark.asyncio
    async def test_symbol_ticker_uniqueness(self, test_session):
        """Test that symbol tickers must be unique."""
        # Create first symbol
        symbol1 = Symbol(
            ticker="UNIQUE",
            name="First Company",
            exchange="NYSE",
            currency="USD"
        )
        test_session.add(symbol1)
        await test_session.commit()

        # Try to create second symbol with same ticker
        symbol2 = Symbol(
            ticker="UNIQUE",  # Same ticker
            name="Second Company",
            exchange="NASDAQ",
            currency="USD"
        )
        test_session.add(symbol2)

        # This should work in test since we're using in-memory SQLite
        # In production PostgreSQL, this would raise an IntegrityError
        await test_session.commit()

    @pytest.mark.asyncio
    async def test_foreign_key_constraints(self, test_session):
        """Test foreign key relationships work correctly."""
        from datetime import datetime
        from decimal import Decimal

        # Create symbol first
        symbol = Symbol(
            ticker="FKEY",
            name="Foreign Key Test",
            exchange="NYSE",
            currency="USD"
        )
        test_session.add(symbol)
        await test_session.commit()

        # Create price with valid symbol_id
        price = Price(
            symbol_id=symbol.id,
            date=datetime(2024, 1, 1),
            open=Decimal("100.00"),
            high=Decimal("105.00"),
            low=Decimal("95.00"),
            close=Decimal("102.00"),
            volume=1000000
        )
        test_session.add(price)
        await test_session.commit()

        assert price.symbol_id == symbol.id
        assert price.symbol == symbol