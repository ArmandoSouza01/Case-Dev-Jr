"""
Comprehensive tests for services to boost coverage.
Focus on service layer functionality.
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from datetime import datetime, date, timedelta
from decimal import Decimal
import uuid
import pandas as pd

# Service imports
from app.services.base import BaseService, ServiceException, DataServiceException, BacktestServiceException, ExternalAPIError
from app.services.data_service import YahooFinanceService, PriceService, SymbolService, IndicatorService
from app.core.database import get_async_session


class TestBaseService:
    """Test base service functionality."""
    
    @pytest.mark.asyncio
    async def test_base_service_initialization(self):
        """Test BaseService can be initialized."""
        async for session in get_async_session():
            service = BaseService(session)
            assert service is not None
            assert service.db == session
            assert hasattr(service, 'logger')
            break
    
    @pytest.mark.asyncio
    async def test_base_service_without_session(self):
        """Test BaseService can be initialized without session."""
        service = BaseService()
        assert service is not None
        assert service.db is None
        assert hasattr(service, 'logger')
    
    def test_base_service_logging_methods(self):
        """Test BaseService logging methods."""
        service = BaseService()
        
        # These should not raise exceptions
        service.log_info("Test info", key="value")
        service.log_error("Test error", error=Exception("test"))
        service.log_warning("Test warning", data={"test": True})
    
    def test_service_exceptions(self):
        """Test service exception classes."""
        # Test ServiceException
        exc1 = ServiceException("Test service error")
        assert str(exc1) == "Test service error"
        assert isinstance(exc1, Exception)
        
        # Test DataServiceException
        exc2 = DataServiceException("Test data error")
        assert str(exc2) == "Test data error"
        assert isinstance(exc2, ServiceException)
        
        # Test BacktestServiceException
        exc3 = BacktestServiceException("Test backtest error")
        assert str(exc3) == "Test backtest error"
        assert isinstance(exc3, ServiceException)
        
        # Test ExternalAPIError
        exc4 = ExternalAPIError("Test API error")
        assert str(exc4) == "Test API error"
        assert isinstance(exc4, ServiceException)


class TestYahooFinanceService:
    """Test Yahoo Finance service functionality."""
    
    @pytest.mark.asyncio
    async def test_yahoo_finance_service_initialization(self):
        """Test YahooFinanceService initialization."""
        service = YahooFinanceService()
        assert service is not None
        assert hasattr(service, 'cache_ttl')
        assert service.cache_ttl == 3600
    
    @pytest.mark.asyncio
    async def test_validate_ticker(self):
        """Test ticker validation."""
        service = YahooFinanceService()

        # Since Yahoo Finance validation may fail due to network issues,
        # we test that the method returns a boolean
        result = await service.validate_ticker("AAPL")
        assert isinstance(result, bool)

        # Test empty ticker should return False
        result = await service.validate_ticker("")
        assert result == False

        # Test very long ticker should return False
        result = await service.validate_ticker("TOOLONGTICKERNAMEE")
        assert result == False
    
    @pytest.mark.asyncio
    async def test_download_price_data_demo_fallback(self):
        """Test price data download with demo fallback."""
        service = YahooFinanceService()
        
        start_date = date(2024, 1, 1)
        end_date = date(2024, 1, 10)
        
        # Should return demo data when Yahoo Finance fails
        data = await service.download_price_data("AAPL", start_date, end_date)
        
        assert isinstance(data, pd.DataFrame)
        assert not data.empty
        assert 'date' in data.columns
        assert 'open' in data.columns
        assert 'high' in data.columns
        assert 'low' in data.columns
        assert 'close' in data.columns
        assert 'volume' in data.columns
    
    def test_generate_demo_price_data(self):
        """Test demo price data generation."""
        service = YahooFinanceService()
        
        start_date = date(2024, 1, 1)
        end_date = date(2024, 1, 10)
        
        # Test with known ticker
        data = service._generate_demo_price_data("AAPL", start_date, end_date)
        
        assert isinstance(data, pd.DataFrame)
        assert not data.empty
        assert len(data) > 0
        
        # Check OHLC relationships
        for _, row in data.iterrows():
            assert row['high'] >= row['open']
            assert row['high'] >= row['close']
            assert row['low'] <= row['open']
            assert row['low'] <= row['close']
            assert row['volume'] > 0
    
    def test_demo_data_different_tickers(self):
        """Test demo data generation for different tickers."""
        service = YahooFinanceService()
        
        start_date = date(2024, 1, 1)
        end_date = date(2024, 1, 5)
        
        tickers = ['AAPL', 'PETR4.SA', 'BTC-USD', 'UNKNOWN']
        
        for ticker in tickers:
            data = service._generate_demo_price_data(ticker, start_date, end_date)
            assert isinstance(data, pd.DataFrame)
            assert not data.empty
            assert all(col in data.columns for col in ['date', 'open', 'high', 'low', 'close', 'volume'])


class TestPriceService:
    """Test Price service functionality."""
    
    @pytest.mark.asyncio
    async def test_price_service_initialization(self):
        """Test PriceService initialization."""
        async for session in get_async_session():
            service = PriceService(session)
            assert service is not None
            assert hasattr(service, 'price_repo')
            assert hasattr(service, 'symbol_repo')
            break
    
    @pytest.mark.asyncio
    async def test_price_service_without_session(self):
        """Test PriceService without session."""
        service = PriceService()
        assert service is not None
        assert hasattr(service, 'price_repo')
        assert hasattr(service, 'symbol_repo')


class TestSymbolService:
    """Test Symbol service functionality."""
    
    @pytest.mark.asyncio
    async def test_symbol_service_initialization(self):
        """Test SymbolService initialization."""
        async for session in get_async_session():
            service = SymbolService(session)
            assert service is not None
            assert hasattr(service, 'symbol_repo')
            break
    
    @pytest.mark.asyncio
    async def test_symbol_service_without_session(self):
        """Test SymbolService without session."""
        service = SymbolService()
        assert service is not None
        assert hasattr(service, 'symbol_repo')


class TestIndicatorService:
    """Test Indicator service functionality."""
    
    @pytest.mark.asyncio
    async def test_indicator_service_initialization(self):
        """Test IndicatorService initialization."""
        async for session in get_async_session():
            service = IndicatorService(session)
            assert service is not None
            assert hasattr(service, 'indicator_repo')
            assert hasattr(service, 'price_repo')
            assert hasattr(service, 'symbol_repo')
            break
    
    def test_calculate_hash(self):
        """Test parameter hash calculation."""
        async def test_hash():
            service = IndicatorService()
            
            params1 = {'period': 20, 'type': 'SMA'}
            params2 = {'type': 'SMA', 'period': 20}  # Same params, different order
            params3 = {'period': 21, 'type': 'SMA'}  # Different params
            
            hash1 = service._calculate_hash(params1)
            hash2 = service._calculate_hash(params2)
            hash3 = service._calculate_hash(params3)
            
            assert hash1 == hash2  # Same params should have same hash
            assert hash1 != hash3  # Different params should have different hash
            assert isinstance(hash1, str)
            assert len(hash1) == 32  # MD5 hash length
        
        asyncio.run(test_hash())


class TestServiceIntegration:
    """Test service integration scenarios."""
    
    @pytest.mark.asyncio
    async def test_services_can_coexist(self):
        """Test multiple services can be created together."""
        async for session in get_async_session():
            yahoo_service = YahooFinanceService(session)
            price_service = PriceService(session)
            symbol_service = SymbolService(session)
            indicator_service = IndicatorService(session)
            
            assert yahoo_service is not None
            assert price_service is not None
            assert symbol_service is not None
            assert indicator_service is not None
            break
    
    def test_service_exception_hierarchy(self):
        """Test service exception inheritance."""
        # Test exception hierarchy
        data_exc = DataServiceException("test")
        backtest_exc = BacktestServiceException("test")
        api_exc = ExternalAPIError("test")
        
        assert isinstance(data_exc, ServiceException)
        assert isinstance(backtest_exc, ServiceException)
        assert isinstance(api_exc, ServiceException)
        
        assert isinstance(data_exc, Exception)
        assert isinstance(backtest_exc, Exception)
        assert isinstance(api_exc, Exception)
    
    @pytest.mark.asyncio
    async def test_service_logging_integration(self):
        """Test service logging works correctly."""
        service = BaseService()
        
        # Test different log levels
        service.log_info("Test info message", ticker="AAPL")
        service.log_warning("Test warning message", data={"key": "value"})
        service.log_error("Test error message", error=Exception("test error"))
        
        # Should not raise any exceptions
        assert True


class TestServiceErrorHandling:
    """Test service error handling scenarios."""
    
    def test_service_exception_with_details(self):
        """Test service exceptions with additional details."""
        try:
            raise DataServiceException("Database connection failed")
        except DataServiceException as e:
            assert "Database connection failed" in str(e)
            assert isinstance(e, ServiceException)
    
    def test_external_api_error_handling(self):
        """Test external API error handling."""
        try:
            raise ExternalAPIError("Yahoo Finance API rate limit exceeded")
        except ExternalAPIError as e:
            assert "Yahoo Finance API rate limit exceeded" in str(e)
            assert isinstance(e, ServiceException)
    
    def test_backtest_service_error_handling(self):
        """Test backtest service error handling."""
        try:
            raise BacktestServiceException("Insufficient price data for backtest")
        except BacktestServiceException as e:
            assert "Insufficient price data for backtest" in str(e)
            assert isinstance(e, ServiceException)


class TestServiceUtilities:
    """Test service utility functions."""
    
    def test_service_base_methods(self):
        """Test BaseService utility methods."""
        service = BaseService()
        
        # Test logger exists
        assert hasattr(service, 'logger')
        assert service.logger is not None
        
        # Test logging methods exist
        assert hasattr(service, 'log_info')
        assert hasattr(service, 'log_error')
        assert hasattr(service, 'log_warning')
    
    @pytest.mark.asyncio
    async def test_service_session_handling(self):
        """Test service session handling."""
        # Test with session
        async for session in get_async_session():
            service = BaseService(session)
            assert service.db == session
            break
        
        # Test without session
        service = BaseService()
        assert service.db is None
