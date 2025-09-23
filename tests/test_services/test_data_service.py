"""
Tests for data service.
"""
import pytest
from datetime import date, datetime
from unittest.mock import Mock, patch, AsyncMock
import pandas as pd

from app.services.data_service import (
    SymbolService, PriceService, IndicatorService,
    SymbolRepository, PriceRepository, IndicatorRepository,
    YahooFinanceService
)
from app.schemas.data_schemas import SymbolCreate, DataSyncRequest, DataUpdateRequest
from app.services.base import NotFoundError, DataServiceException, ExternalAPIError


class TestSymbolRepository:
    """Test symbol repository."""

    @pytest.mark.asyncio
    async def test_create_symbol(self, test_session):
        """Test creating a symbol."""
        repo = SymbolRepository(test_session)

        symbol_data = {
            "ticker": "AAPL",
            "name": "Apple Inc",
            "exchange": "NASDAQ",
            "currency": "USD"
        }

        symbol = await repo.create(symbol_data)

        assert symbol.id is not None
        assert symbol.ticker == "AAPL"
        assert symbol.name == "Apple Inc"

    @pytest.mark.asyncio
    async def test_get_by_ticker(self, test_session):
        """Test getting symbol by ticker."""
        repo = SymbolRepository(test_session)

        # Create symbol first
        symbol_data = {
            "ticker": "AAPL",
            "name": "Apple Inc",
            "exchange": "NASDAQ",
            "currency": "USD"
        }

        created_symbol = await repo.create(symbol_data)

        # Get by ticker
        retrieved_symbol = await repo.get_by_ticker("AAPL")

        assert retrieved_symbol is not None
        assert retrieved_symbol.id == created_symbol.id
        assert retrieved_symbol.ticker == "AAPL"

    @pytest.mark.asyncio
    async def test_get_by_ticker_not_found(self, test_session):
        """Test getting non-existent symbol."""
        repo = SymbolRepository(test_session)

        result = await repo.get_by_ticker("NONEXISTENT")
        assert result is None

    @pytest.mark.asyncio
    async def test_search_symbols(self, test_session):
        """Test searching symbols."""
        repo = SymbolRepository(test_session)

        # Create test symbols
        symbols = [
            {"ticker": "AAPL", "name": "Apple Inc", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "MSFT", "name": "Microsoft Corp", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "GOOGL", "name": "Alphabet Inc", "exchange": "NASDAQ", "currency": "USD"},
        ]

        for symbol_data in symbols:
            await repo.create(symbol_data)

        # Search by ticker
        results = await repo.search_symbols("AAPL")
        assert len(results) >= 1
        assert any(s.ticker == "AAPL" for s in results)

        # Search by partial name
        results = await repo.search_symbols("Apple")
        assert len(results) >= 1
        assert any(s.name == "Apple Inc" for s in results)


class TestYahooFinanceService:
    """Test Yahoo Finance service."""

    @pytest.mark.asyncio
    async def test_download_price_data_mock(self, test_session):
        """Test price data download with mock."""
        service = YahooFinanceService(test_session)

        # Mock yfinance
        mock_data = pd.DataFrame({
            'Date': pd.date_range('2023-01-01', '2023-01-05'),
            'Open': [150.0, 151.0, 152.0, 153.0, 154.0],
            'High': [151.0, 152.0, 153.0, 154.0, 155.0],
            'Low': [149.0, 150.0, 151.0, 152.0, 153.0],
            'Close': [150.5, 151.5, 152.5, 153.5, 154.5],
            'Volume': [1000000, 1100000, 1200000, 1300000, 1400000]
        })
        mock_data.index = mock_data['Date']

        with patch('yfinance.Ticker') as mock_ticker:
            mock_instance = Mock()
            mock_instance.history.return_value = mock_data
            mock_ticker.return_value = mock_instance

            result = await service.download_price_data(
                ticker="AAPL",
                start_date=date(2023, 1, 1),
                end_date=date(2023, 1, 5)
            )

            assert isinstance(result, pd.DataFrame)
            assert len(result) == 5
            assert 'open' in result.columns
            assert 'close' in result.columns

    @pytest.mark.asyncio
    async def test_download_price_data_no_data(self, test_session):
        """Test price data download with no data."""
        service = YahooFinanceService(test_session)

        # Mock empty data
        empty_data = pd.DataFrame()

        with patch('yfinance.Ticker') as mock_ticker:
            mock_instance = Mock()
            mock_instance.history.return_value = empty_data
            mock_ticker.return_value = mock_instance

            with pytest.raises(ExternalAPIError, match="No data found"):
                await service.download_price_data(
                    ticker="INVALID",
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 5)
                )

    @pytest.mark.asyncio
    async def test_validate_ticker(self, test_session):
        """Test ticker validation."""
        service = YahooFinanceService(test_session)

        # Mock valid ticker
        with patch('yfinance.Ticker') as mock_ticker:
            mock_instance = Mock()
            mock_instance.info = {'symbol': 'AAPL', 'longName': 'Apple Inc.'}
            mock_ticker.return_value = mock_instance

            result = await service.validate_ticker("AAPL")
            assert result is True

        # Mock invalid ticker
        with patch('yfinance.Ticker') as mock_ticker:
            mock_instance = Mock()
            mock_instance.info = {}
            mock_ticker.return_value = mock_instance

            result = await service.validate_ticker("INVALID")
            assert result is False

    @pytest.mark.asyncio
    async def test_get_ticker_info(self, test_session):
        """Test getting ticker information."""
        service = YahooFinanceService(test_session)

        mock_info = {
            'symbol': 'AAPL',
            'longName': 'Apple Inc.',
            'exchange': 'NASDAQ',
            'currency': 'USD',
            'sector': 'Technology',
            'industry': 'Consumer Electronics',
            'marketCap': 3000000000000
        }

        with patch('yfinance.Ticker') as mock_ticker:
            mock_instance = Mock()
            mock_instance.info = mock_info
            mock_ticker.return_value = mock_instance

            result = await service.get_ticker_info("AAPL")

            assert result['symbol'] == 'AAPL'
            assert result['name'] == 'Apple Inc.'
            assert result['exchange'] == 'NASDAQ'
            assert result['currency'] == 'USD'


class TestSymbolService:
    """Test symbol service."""

    @pytest.mark.asyncio
    async def test_create_symbol_success(self, test_session):
        """Test successful symbol creation."""
        service = SymbolService(test_session)

        # Mock dependencies
        with patch.object(service.symbol_repo, 'get_by_ticker') as mock_get:
            mock_get.return_value = None  # Symbol doesn't exist

            with patch.object(service.yf_service, 'validate_ticker') as mock_validate:
                mock_validate.return_value = True

                with patch.object(service.yf_service, 'get_ticker_info') as mock_info:
                    mock_info.return_value = {
                        'name': 'Apple Inc.',
                        'exchange': 'NASDAQ',
                        'currency': 'USD'
                    }

                    with patch.object(service.symbol_repo, 'create') as mock_create:
                        mock_symbol = Mock()
                        mock_symbol.ticker = "AAPL"
                        mock_symbol.id = "symbol-id"
                        mock_create.return_value = mock_symbol

                        symbol_data = SymbolCreate(
                            ticker="AAPL",
                            name="Apple Inc",
                            exchange="NASDAQ",
                            currency="USD"
                        )

                        result = await service.create_symbol(symbol_data)
                        assert result.ticker == "AAPL"

    @pytest.mark.asyncio
    async def test_create_symbol_already_exists(self, test_session):
        """Test creating symbol that already exists."""
        service = SymbolService(test_session)

        # Mock existing symbol
        with patch.object(service.symbol_repo, 'get_by_ticker') as mock_get:
            mock_get.return_value = Mock()  # Symbol exists

            symbol_data = SymbolCreate(ticker="AAPL")

            with pytest.raises(DataServiceException, match="already exists"):
                await service.create_symbol(symbol_data)

    @pytest.mark.asyncio
    async def test_create_symbol_invalid_ticker(self, test_session):
        """Test creating symbol with invalid ticker."""
        service = SymbolService(test_session)

        with patch.object(service.symbol_repo, 'get_by_ticker') as mock_get:
            mock_get.return_value = None

            with patch.object(service.yf_service, 'validate_ticker') as mock_validate:
                mock_validate.return_value = False

                symbol_data = SymbolCreate(ticker="INVALID")

                with pytest.raises(DataServiceException, match="Invalid ticker"):
                    await service.create_symbol(symbol_data)


class TestPriceService:
    """Test price service."""

    @pytest.mark.asyncio
    async def test_sync_price_data_success(self, test_session):
        """Test successful price data sync."""
        service = PriceService(test_session)

        # Mock dependencies
        mock_symbol = Mock()
        mock_symbol.id = "symbol-id"

        mock_price_data = pd.DataFrame({
            'date': pd.date_range('2023-01-01', '2023-01-05'),
            'open': [150.0, 151.0, 152.0, 153.0, 154.0],
            'high': [151.0, 152.0, 153.0, 154.0, 155.0],
            'low': [149.0, 150.0, 151.0, 152.0, 153.0],
            'close': [150.5, 151.5, 152.5, 153.5, 154.5],
            'volume': [1000000, 1100000, 1200000, 1300000, 1400000]
        })

        with patch.object(service.symbol_repo, 'get_by_ticker') as mock_get_symbol:
            mock_get_symbol.return_value = mock_symbol

            with patch.object(service.price_repo, 'get_latest_price_date') as mock_latest:
                mock_latest.return_value = None

                with patch.object(service.yf_service, 'download_price_data') as mock_download:
                    mock_download.return_value = mock_price_data

                    with patch.object(service.price_repo, 'upsert_prices') as mock_upsert:
                        mock_upsert.return_value = 5

                        sync_request = DataSyncRequest(
                            ticker="AAPL",
                            start_date=date(2023, 1, 1),
                            end_date=date(2023, 1, 5),
                            source="yahoo_finance"
                        )

                        result = await service.sync_price_data(sync_request)

                        assert result.ticker == "AAPL"
                        assert result.records_added == 5

    @pytest.mark.asyncio
    async def test_sync_price_data_symbol_not_found(self, test_session):
        """Test price sync with non-existent symbol."""
        service = PriceService(test_session)

        with patch.object(service.symbol_repo, 'get_by_ticker') as mock_get_symbol:
            mock_get_symbol.return_value = None

            sync_request = DataSyncRequest(
                ticker="INVALID",
                source="yahoo_finance"
            )

            with pytest.raises(NotFoundError, match="Symbol INVALID not found"):
                await service.sync_price_data(sync_request)


class TestIndicatorService:
    """Test indicator service."""

    @pytest.mark.asyncio
    async def test_calculate_indicators_success(self, test_session):
        """Test successful indicator calculation."""
        service = IndicatorService(test_session)

        # Mock dependencies
        mock_symbol = Mock()
        mock_symbol.id = "symbol-id"

        mock_prices = [
            Mock(date=date(2023, 1, 1), open=150.0, high=151.0, low=149.0, close=150.5, volume=1000000),
            Mock(date=date(2023, 1, 2), open=150.5, high=152.0, low=150.0, close=151.5, volume=1100000),
            Mock(date=date(2023, 1, 3), open=151.5, high=153.0, low=151.0, close=152.5, volume=1200000),
        ]

        with patch.object(service.symbol_repo, 'get_by_ticker') as mock_get_symbol:
            mock_get_symbol.return_value = mock_symbol

            with patch.object(service.price_repo, 'get_price_range') as mock_get_prices:
                mock_get_prices.return_value = mock_prices

                with patch.object(service.indicator_repo, 'upsert_indicators') as mock_upsert:
                    mock_upsert.return_value = 3

                    update_request = DataUpdateRequest(
                        ticker="AAPL",
                        indicators=["SMA_20", "RSI_14"],
                        start_date=date(2023, 1, 1),
                        end_date=date(2023, 1, 3)
                    )

                    result = await service.calculate_indicators(update_request)

                    assert "SMA_20" in result
                    assert "RSI_14" in result

    def test_calculate_hash(self, test_session):
        """Test parameter hash calculation."""
        service = IndicatorService(test_session)

        params1 = {"period": 20, "multiplier": 2.0}
        params2 = {"multiplier": 2.0, "period": 20}  # Same params, different order

        hash1 = service._calculate_hash(params1)
        hash2 = service._calculate_hash(params2)

        assert hash1 == hash2  # Should be the same regardless of order

    @pytest.mark.asyncio
    async def test_calculate_indicators_no_data(self, test_session):
        """Test indicator calculation with no price data."""
        service = IndicatorService(test_session)

        mock_symbol = Mock()
        mock_symbol.id = "symbol-id"

        with patch.object(service.symbol_repo, 'get_by_ticker') as mock_get_symbol:
            mock_get_symbol.return_value = mock_symbol

            with patch.object(service.price_repo, 'get_price_range') as mock_get_prices:
                mock_get_prices.return_value = []

                update_request = DataUpdateRequest(
                    ticker="AAPL",
                    indicators=["SMA_20"]
                )

                with pytest.raises(DataServiceException, match="No price data found"):
                    await service.calculate_indicators(update_request)


@pytest.mark.integration
class TestDataServiceIntegration:
    """Integration tests for data services."""

    @pytest.mark.asyncio
    async def test_symbol_creation_and_data_sync_workflow(self, test_session):
        """Test complete symbol and data workflow."""
        symbol_service = SymbolService(test_session)
        price_service = PriceService(test_session)

        # Mock external dependencies
        with patch.object(symbol_service.yf_service, 'validate_ticker') as mock_validate:
            mock_validate.return_value = True

            with patch.object(symbol_service.yf_service, 'get_ticker_info') as mock_info:
                mock_info.return_value = {
                    'name': 'Test Company',
                    'exchange': 'TEST',
                    'currency': 'USD'
                }

                # Create symbol
                symbol_data = SymbolCreate(
                    ticker="TEST",
                    name="Test Company"
                )

                symbol = await symbol_service.create_symbol(symbol_data)
                assert symbol.ticker == "TEST"

                # Now test price sync for this symbol
                mock_price_data = pd.DataFrame({
                    'date': pd.date_range('2023-01-01', '2023-01-05'),
                    'open': [100.0, 101.0, 102.0, 103.0, 104.0],
                    'high': [101.0, 102.0, 103.0, 104.0, 105.0],
                    'low': [99.0, 100.0, 101.0, 102.0, 103.0],
                    'close': [100.5, 101.5, 102.5, 103.5, 104.5],
                    'volume': [1000000, 1100000, 1200000, 1300000, 1400000]
                })

                with patch.object(price_service.yf_service, 'download_price_data') as mock_download:
                    mock_download.return_value = mock_price_data

                    sync_request = DataSyncRequest(
                        ticker="TEST",
                        start_date=date(2023, 1, 1),
                        end_date=date(2023, 1, 5),
                        source="yahoo_finance"
                    )

                    sync_result = await price_service.sync_price_data(sync_request)
                    assert sync_result.ticker == "TEST"
                    assert sync_result.records_added > 0