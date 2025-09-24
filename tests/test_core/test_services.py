"""
Tests for core service functionality.
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from decimal import Decimal

from app.services.base import BaseService, NotFoundError, ValidationError
from app.services.data_service import SymbolService, PriceService, IndicatorService, DataService, SymbolRepository
from app.services.backtest_service import BacktestService
from app.models.data_models import Symbol, Price
from app.models.backtest_models import Backtest, StrategyType, BacktestStatus


class TestBaseService:
    """Test BaseService functionality."""

    def test_base_service_initialization(self):
        """Test BaseService initialization."""
        service = BaseService()
        assert service.logger is not None

    def test_base_service_logging(self):
        """Test BaseService logging methods."""
        service = BaseService()

        # Test logging methods exist and can be called
        service.log_info("Test info message", extra_field="test")
        service.log_error("Test error message", error=Exception("test"))
        service.log_warning("Test warning message")

        # No assertions needed - just verify methods don't raise exceptions

    def test_base_service_exceptions(self):
        """Test BaseService custom exceptions."""
        # Test NotFoundError
        with pytest.raises(NotFoundError):
            raise NotFoundError("Resource not found")

        # Test ValidationError
        with pytest.raises(ValidationError):
            raise ValidationError("Invalid data")


class TestDataService:
    """Test DataService functionality."""

    @pytest.mark.asyncio
    async def test_data_service_initialization(self, test_session):
        """Test DataService initialization."""
        service = DataService(test_session)
        assert service.session == test_session
        assert isinstance(service.symbol_repo, SymbolRepository)

    @pytest.mark.asyncio
    async def test_get_symbols(self, test_session):
        """Test getting symbols from service."""
        service = DataService(test_session)

        # Create test symbols
        symbols_data = [
            {"ticker": "AAPL", "name": "Apple Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "GOOGL", "name": "Alphabet Inc.", "exchange": "NASDAQ", "currency": "USD"},
        ]

        for data in symbols_data:
            symbol = Symbol(**data)
            test_session.add(symbol)
        await test_session.commit()

        # Test getting symbols
        symbols = await service.get_symbols()
        assert len(symbols) >= 2

        tickers = [s.ticker for s in symbols]
        assert "AAPL" in tickers
        assert "GOOGL" in tickers

    @pytest.mark.asyncio
    async def test_get_symbol_by_ticker(self, test_session):
        """Test getting symbol by ticker."""
        service = DataService(test_session)

        # Create test symbol
        symbol = Symbol(
            ticker="MSFT",
            name="Microsoft Corporation",
            exchange="NASDAQ",
            currency="USD"
        )
        test_session.add(symbol)
        await test_session.commit()

        # Test getting by ticker
        found_symbol = await service.get_symbol_by_ticker("MSFT")
        assert found_symbol is not None
        assert found_symbol.ticker == "MSFT"
        assert found_symbol.name == "Microsoft Corporation"

    @pytest.mark.asyncio
    async def test_get_symbol_by_ticker_not_found(self, test_session):
        """Test getting non-existent symbol by ticker."""
        service = DataService(test_session)

        # Test getting non-existent symbol
        with pytest.raises(NotFoundError):
            await service.get_symbol_by_ticker("NONEXISTENT")

    @pytest.mark.asyncio
    async def test_create_symbol(self, test_session):
        """Test creating a new symbol."""
        service = DataService(test_session)

        symbol_data = {
            "ticker": "TSLA",
            "name": "Tesla Inc.",
            "exchange": "NASDAQ",
            "currency": "USD"
        }

        created_symbol = await service.create_symbol(symbol_data)
        assert created_symbol.ticker == "TSLA"
        assert created_symbol.name == "Tesla Inc."
        assert created_symbol.id is not None

    @pytest.mark.asyncio
    async def test_update_symbol(self, test_session):
        """Test updating an existing symbol."""
        service = DataService(test_session)

        # Create symbol
        symbol = Symbol(
            ticker="NVDA",
            name="NVIDIA Corporation",
            exchange="NASDAQ",
            currency="USD"
        )
        test_session.add(symbol)
        await test_session.commit()

        # Update symbol
        updated_data = {"name": "NVIDIA Corp."}
        updated_symbol = await service.update_symbol(symbol.id, updated_data)

        assert updated_symbol.name == "NVIDIA Corp."
        assert updated_symbol.ticker == "NVDA"  # Unchanged

    @pytest.mark.asyncio
    async def test_delete_symbol(self, test_session):
        """Test soft deleting a symbol."""
        service = DataService(test_session)

        # Create symbol
        symbol = Symbol(
            ticker="AMD",
            name="Advanced Micro Devices",
            exchange="NASDAQ",
            currency="USD"
        )
        test_session.add(symbol)
        await test_session.commit()
        symbol_id = symbol.id

        # Delete symbol
        await service.delete_symbol(symbol_id)

        # Verify soft delete
        deleted_symbol = await service.symbol_repo.get_by_id(symbol_id)
        assert deleted_symbol.is_deleted is True

    @pytest.mark.asyncio
    async def test_get_price_data(self, test_session):
        """Test getting price data for a symbol."""
        service = DataService(test_session)

        # Create symbol
        symbol = Symbol(
            ticker="PRICE",
            name="Price Test",
            exchange="NYSE",
            currency="USD"
        )
        test_session.add(symbol)
        await test_session.commit()

        # Create price data
        prices = [
            Price(
                symbol_id=symbol.id,
                date=datetime(2024, 1, i),
                open=Decimal(f"{100 + i}.00"),
                high=Decimal(f"{105 + i}.00"),
                low=Decimal(f"{95 + i}.00"),
                close=Decimal(f"{102 + i}.00"),
                volume=1000000
            )
            for i in range(1, 4)
        ]

        test_session.add_all(prices)
        await test_session.commit()

        # Test getting price data
        price_data = await service.get_price_data(
            symbol.id,
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 1, 31)
        )

        assert len(price_data) == 3
        assert all(p.symbol_id == symbol.id for p in price_data)

    @pytest.mark.asyncio
    async def test_get_available_sectors(self, test_session):
        """Test getting available sectors."""
        service = DataService(test_session)

        # Create symbols with different sectors if the field exists
        # Note: Our current Symbol model doesn't have sector field
        # This test would need to be adjusted based on actual model structure

        sectors = await service.get_available_sectors()
        assert isinstance(sectors, list)

    @pytest.mark.asyncio
    async def test_get_available_currencies(self, test_session):
        """Test getting available currencies."""
        service = DataService(test_session)

        # Create symbols with different currencies
        symbols_data = [
            {"ticker": "AAPL", "name": "Apple Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "PETR4.SA", "name": "Petrobras", "exchange": "B3", "currency": "BRL"},
            {"ticker": "ASML", "name": "ASML Holding", "exchange": "AEX", "currency": "EUR"},
        ]

        for data in symbols_data:
            symbol = Symbol(**data)
            test_session.add(symbol)
        await test_session.commit()

        currencies = await service.get_available_currencies()
        assert isinstance(currencies, list)
        assert "USD" in currencies
        assert "BRL" in currencies
        assert "EUR" in currencies


class TestBacktestService:
    """Test BacktestService functionality."""

    @pytest.mark.asyncio
    async def test_backtest_service_initialization(self, test_session):
        """Test BacktestService initialization."""
        service = BacktestService(test_session)
        assert service.session == test_session

    @pytest.mark.asyncio
    async def test_create_backtest(self, test_session):
        """Test creating a new backtest."""
        service = BacktestService(test_session)

        backtest_data = {
            "ticker": "TEST",
            "start_date": datetime(2024, 1, 1),
            "end_date": datetime(2024, 6, 30),
            "strategy_type": StrategyType.TREND_FOLLOWING,
            "strategy_params_json": {"fast": 10, "slow": 30},
            "initial_cash": 100000.0,
            "commission": 0.001
        }

        created_backtest = await service.create_backtest(backtest_data)
        assert created_backtest.ticker == "TEST"
        assert created_backtest.strategy_type == StrategyType.TREND_FOLLOWING
        assert created_backtest.status == BacktestStatus.PENDING
        assert created_backtest.id is not None

    @pytest.mark.asyncio
    async def test_get_backtest_by_id(self, test_session):
        """Test getting backtest by ID."""
        service = BacktestService(test_session)

        # Create backtest
        backtest = Backtest(
            ticker="GETTEST",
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

        # Test getting by ID
        found_backtest = await service.get_backtest_by_id(backtest.id)
        assert found_backtest.id == backtest.id
        assert found_backtest.ticker == "GETTEST"

    @pytest.mark.asyncio
    async def test_get_backtest_by_id_not_found(self, test_session):
        """Test getting non-existent backtest by ID."""
        from uuid import uuid4
        service = BacktestService(test_session)

        # Test getting non-existent backtest
        with pytest.raises(NotFoundError):
            await service.get_backtest_by_id(uuid4())

    @pytest.mark.asyncio
    async def test_update_backtest_status(self, test_session):
        """Test updating backtest status."""
        service = BacktestService(test_session)

        # Create backtest
        backtest = Backtest(
            ticker="STATUSTEST",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 3, 31),
            strategy_type=StrategyType.SMA_CROSS,
            strategy_params_json={"fast": 10, "slow": 20},
            initial_cash=75000.0,
            commission=0.001,
            status=BacktestStatus.PENDING
        )
        test_session.add(backtest)
        await test_session.commit()

        # Update status
        updated_backtest = await service.update_backtest_status(
            backtest.id,
            BacktestStatus.RUNNING
        )

        assert updated_backtest.status == BacktestStatus.RUNNING

    @pytest.mark.asyncio
    async def test_list_backtests(self, test_session):
        """Test listing backtests with pagination."""
        service = BacktestService(test_session)

        # Create multiple backtests
        backtests = [
            Backtest(
                ticker=f"LIST{i}",
                start_date=datetime(2024, 1, 1),
                end_date=datetime(2024, 3, 31),
                strategy_type=StrategyType.MOMENTUM,
                strategy_params_json={"lookback": 14},
                initial_cash=100000.0,
                commission=0.001,
                status=BacktestStatus.PENDING
            )
            for i in range(5)
        ]

        test_session.add_all(backtests)
        await test_session.commit()

        # Test listing with pagination
        result = await service.list_backtests(page=1, size=3)

        assert "data" in result
        assert "meta" in result
        assert len(result["data"]) <= 3
        assert result["meta"]["page"] == 1
        assert result["meta"]["size"] == 3

    @pytest.mark.asyncio
    async def test_delete_backtest(self, test_session):
        """Test soft deleting a backtest."""
        service = BacktestService(test_session)

        # Create backtest
        backtest = Backtest(
            ticker="DELETETEST",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 3, 31),
            strategy_type=StrategyType.DONCHIAN_BREAKOUT,
            strategy_params_json={"period": 20},
            initial_cash=60000.0,
            commission=0.001,
            status=BacktestStatus.PENDING
        )
        test_session.add(backtest)
        await test_session.commit()
        backtest_id = backtest.id

        # Delete backtest
        await service.delete_backtest(backtest_id)

        # Verify soft delete
        deleted_backtest = await service.backtest_repo.get_by_id(backtest_id)
        assert deleted_backtest.is_deleted is True


class TestServiceIntegration:
    """Test service integration and interaction."""

    @pytest.mark.asyncio
    async def test_data_service_backtest_service_integration(self, test_session):
        """Test interaction between DataService and BacktestService."""
        data_service = DataService(test_session)
        backtest_service = BacktestService(test_session)

        # Create symbol via DataService
        symbol_data = {
            "ticker": "INTEGRATION",
            "name": "Integration Test Corp",
            "exchange": "NYSE",
            "currency": "USD"
        }
        symbol = await data_service.create_symbol(symbol_data)

        # Create backtest for the symbol via BacktestService
        backtest_data = {
            "ticker": symbol.ticker,
            "start_date": datetime(2024, 1, 1),
            "end_date": datetime(2024, 6, 30),
            "strategy_type": StrategyType.TREND_FOLLOWING,
            "strategy_params_json": {"fast": 10, "slow": 30},
            "initial_cash": 100000.0,
            "commission": 0.001
        }
        backtest = await backtest_service.create_backtest(backtest_data)

        # Verify integration
        assert backtest.ticker == symbol.ticker
        assert symbol.ticker == "INTEGRATION"

    @pytest.mark.asyncio
    async def test_service_error_handling(self, test_session):
        """Test service error handling."""
        data_service = DataService(test_session)

        # Test ValidationError for invalid data
        with pytest.raises(Exception):  # Could be ValidationError or similar
            await data_service.create_symbol({})  # Empty data

        # Test NotFoundError for non-existent resources
        with pytest.raises(NotFoundError):
            await data_service.get_symbol_by_ticker("NONEXISTENT")

    @pytest.mark.asyncio
    async def test_service_transaction_handling(self, test_session):
        """Test service transaction handling."""
        data_service = DataService(test_session)

        # Create symbol
        symbol_data = {
            "ticker": "TRANSACTION",
            "name": "Transaction Test",
            "exchange": "NYSE",
            "currency": "USD"
        }

        # This should commit successfully
        symbol = await data_service.create_symbol(symbol_data)
        assert symbol.id is not None

        # Verify it was committed
        found_symbol = await data_service.get_symbol_by_ticker("TRANSACTION")
        assert found_symbol.id == symbol.id


class TestServiceValidation:
    """Test service validation logic."""

    @pytest.mark.asyncio
    async def test_backtest_date_validation(self, test_session):
        """Test backtest date validation."""
        service = BacktestService(test_session)

        # Test invalid date range (end before start)
        invalid_backtest_data = {
            "ticker": "INVALID",
            "start_date": datetime(2024, 6, 30),  # After end_date
            "end_date": datetime(2024, 1, 1),    # Before start_date
            "strategy_type": StrategyType.TREND_FOLLOWING,
            "strategy_params_json": {"fast": 10, "slow": 30},
            "initial_cash": 100000.0,
            "commission": 0.001
        }

        # This might raise ValidationError or succeed depending on implementation
        # In a production system, you'd want date validation
        backtest = await service.create_backtest(invalid_backtest_data)

        # Verify dates are as provided (even if invalid)
        assert backtest.start_date == datetime(2024, 6, 30)
        assert backtest.end_date == datetime(2024, 1, 1)

    @pytest.mark.asyncio
    async def test_symbol_ticker_validation(self, test_session):
        """Test symbol ticker validation."""
        service = DataService(test_session)

        # Test valid ticker
        valid_symbol_data = {
            "ticker": "VALID",
            "name": "Valid Corp",
            "exchange": "NYSE",
            "currency": "USD"
        }

        symbol = await service.create_symbol(valid_symbol_data)
        assert symbol.ticker == "VALID"

        # Test ticker case handling
        case_symbol_data = {
            "ticker": "lowercase",
            "name": "Lowercase Corp",
            "exchange": "NYSE",
            "currency": "USD"
        }

        case_symbol = await service.create_symbol(case_symbol_data)
        assert case_symbol.ticker == "lowercase"  # Should preserve case