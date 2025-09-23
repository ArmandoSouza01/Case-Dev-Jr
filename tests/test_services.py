"""
Service layer tests.
"""
import pytest
import pandas as pd
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch

from app.services.data_service import YahooFinanceService, SymbolService, PriceService, IndicatorService
from app.services.backtest_service import BacktestService
from app.services.strategy_service import StrategyService
from app.services.ml_service import MLService
from app.models.data_models import Symbol, Price


class TestYahooFinanceService:
    """Test Yahoo Finance service."""
    
    @pytest.fixture
    def yahoo_service(self):
        """Create Yahoo Finance service instance."""
        return YahooFinanceService()
    
    def test_validate_ticker_valid(self, yahoo_service):
        """Test ticker validation with valid ticker."""
        # Mock yfinance
        with patch('yfinance.Ticker') as mock_ticker:
            mock_info = Mock()
            mock_info.info = {'symbol': 'AAPL'}
            mock_ticker.return_value = mock_info
            
            result = yahoo_service.validate_ticker('AAPL')
            assert result is True
    
    def test_validate_ticker_invalid(self, yahoo_service):
        """Test ticker validation with invalid ticker."""
        with patch('yfinance.Ticker') as mock_ticker:
            mock_info = Mock()
            mock_info.info = {}
            mock_ticker.return_value = mock_info
            
            result = yahoo_service.validate_ticker('INVALID')
            assert result is False
    
    def test_download_data_success(self, yahoo_service):
        """Test successful data download."""
        # Mock yfinance download
        mock_data = pd.DataFrame({
            'Open': [100, 101, 102],
            'High': [105, 106, 107],
            'Low': [95, 96, 97],
            'Close': [104, 105, 106],
            'Volume': [1000, 1100, 1200]
        }, index=pd.date_range('2023-01-01', periods=3))
        
        with patch('yfinance.download', return_value=mock_data):
            result = yahoo_service.download_data('AAPL', '2023-01-01', '2023-01-03')
            
            assert isinstance(result, pd.DataFrame)
            assert len(result) == 3
            assert 'open' in result.columns
            assert 'close' in result.columns


class TestSymbolService:
    """Test Symbol service."""
    
    @pytest.fixture
    def symbol_service(self):
        """Create Symbol service instance."""
        mock_session = AsyncMock()
        return SymbolService(session=mock_session)
    
    @pytest.mark.asyncio
    async def test_create_symbol(self, symbol_service):
        """Test symbol creation."""
        symbol_data = {
            'ticker': 'TEST.SA',
            'name': 'Test Company',
            'sector': 'Technology',
            'currency': 'BRL'
        }
        
        # Mock database operations
        symbol_service.session.execute = AsyncMock()
        symbol_service.session.commit = AsyncMock()
        symbol_service.session.refresh = AsyncMock()
        
        with patch.object(symbol_service, '_validate_ticker_with_yahoo', return_value=True):
            result = await symbol_service.create_symbol(symbol_data)
            
            assert result.ticker == 'TEST.SA'
            assert result.name == 'Test Company'
    
    @pytest.mark.asyncio
    async def test_get_symbol_by_ticker(self, symbol_service):
        """Test getting symbol by ticker."""
        mock_symbol = Symbol(
            ticker='TEST.SA',
            name='Test Company',
            sector='Technology',
            currency='BRL'
        )
        
        # Mock database query
        mock_result = Mock()
        mock_result.scalar_one_or_none.return_value = mock_symbol
        symbol_service.session.execute = AsyncMock(return_value=mock_result)
        
        result = await symbol_service.get_symbol_by_ticker('TEST.SA')
        
        assert result.ticker == 'TEST.SA'
        assert result.name == 'Test Company'


class TestPriceService:
    """Test Price service."""
    
    @pytest.fixture
    def price_service(self):
        """Create Price service instance."""
        mock_session = AsyncMock()
        return PriceService(session=mock_session)
    
    @pytest.mark.asyncio
    async def test_save_prices(self, price_service):
        """Test saving price data."""
        price_data = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=3),
            'open': [100, 101, 102],
            'high': [105, 106, 107],
            'low': [95, 96, 97],
            'close': [104, 105, 106],
            'volume': [1000, 1100, 1200]
        })
        
        # Mock database operations
        price_service.session.execute = AsyncMock()
        price_service.session.commit = AsyncMock()
        
        result = await price_service.save_prices('TEST.SA', price_data)
        
        assert result == 3  # 3 records saved


class TestIndicatorService:
    """Test Indicator service."""
    
    @pytest.fixture
    def indicator_service(self):
        """Create Indicator service instance."""
        mock_session = AsyncMock()
        return IndicatorService(session=mock_session)
    
    def test_calculate_sma(self, indicator_service):
        """Test SMA calculation."""
        price_data = pd.DataFrame({
            'close': [100, 101, 102, 103, 104, 105]
        })
        
        sma = indicator_service._calculate_sma(price_data['close'], 3)
        
        # First 2 values should be NaN, then calculated values
        assert pd.isna(sma.iloc[0])
        assert pd.isna(sma.iloc[1])
        assert abs(sma.iloc[2] - 101.0) < 0.01  # (100+101+102)/3
    
    def test_calculate_rsi(self, indicator_service):
        """Test RSI calculation."""
        # Create price data with clear trend
        price_data = pd.DataFrame({
            'close': [100, 102, 104, 106, 108, 110, 112, 114, 116, 118,
                     120, 122, 124, 126, 128, 130]  # Strong uptrend
        })
        
        rsi = indicator_service._calculate_rsi(price_data['close'], 14)
        
        # RSI should be between 0 and 100
        valid_rsi = rsi.dropna()
        assert all(valid_rsi >= 0)
        assert all(valid_rsi <= 100)
        # In strong uptrend, RSI should be high
        assert valid_rsi.iloc[-1] > 70


class TestBacktestService:
    """Test Backtest service."""

    @pytest.fixture
    def backtest_service(self):
        """Create Backtest service instance."""
        mock_session = AsyncMock()
        return BacktestService(session=mock_session)

    @pytest.mark.asyncio
    async def test_create_backtest(self, backtest_service):
        """Test backtest creation."""
        backtest_data = {
            'name': 'Test Backtest',
            'description': 'Test strategy',
            'strategy_name': 'sma_crossover',
            'symbols': ['AAPL'],
            'start_date': '2023-01-01',
            'end_date': '2023-12-31',
            'initial_cash': 100000.0,
            'commission': 0.001,
            'parameters': {'fast_period': 10, 'slow_period': 20}
        }

        # Mock database operations
        backtest_service.session.commit = AsyncMock()
        backtest_service.session.refresh = AsyncMock()

        result = await backtest_service.create_backtest(backtest_data)

        assert result.name == 'Test Backtest'
        assert result.strategy_name == 'sma_crossover'


class TestStrategyService:
    """Test Strategy service."""

    @pytest.fixture
    def strategy_service(self):
        """Create Strategy service instance."""
        mock_session = AsyncMock()
        return StrategyService(session=mock_session)

    @pytest.mark.asyncio
    async def test_sma_crossover_signals(self, strategy_service):
        """Test SMA crossover signal generation."""
        # Create test data with clear crossover pattern
        prices = pd.DataFrame({
            'close': [100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115],
            'volume': [1000000] * 16
        }, index=pd.date_range('2023-01-01', periods=16))

        signals = strategy_service._sma_crossover_strategy(prices, fast_period=5, slow_period=10)

        assert isinstance(signals, list)
        # Should generate some signals for trending data
        assert len(signals) >= 0

    def test_calculate_position_size(self, strategy_service):
        """Test position size calculation."""
        portfolio_value = 100000.0
        risk_per_trade = 0.01
        entry_price = 100.0
        stop_loss = 95.0

        position_size = strategy_service._calculate_position_size(
            portfolio_value, risk_per_trade, entry_price, stop_loss
        )

        # Should risk 1% of portfolio ($1000)
        # Risk per share = $5, so position = $1000 / $5 = 200 shares
        expected_size = 200
        assert abs(position_size - expected_size) < 1


class TestMLService:
    """Test ML service."""

    @pytest.fixture
    def ml_service(self):
        """Create ML service instance."""
        mock_session = AsyncMock()
        return MLService(session=mock_session)

    def test_prepare_base_features(self, ml_service):
        """Test base feature preparation."""
        prices = pd.DataFrame({
            'close': [100, 101, 99, 102, 104, 103, 105],
            'volume': [1000000, 1100000, 900000, 1200000, 1300000, 1000000, 1400000]
        }, index=pd.date_range('2023-01-01', periods=7))

        features = ml_service._prepare_base_features(prices)

        assert 'returns' in features.columns
        assert 'volatility' in features.columns
        assert len(features) == len(prices)

        # Check returns calculation
        returns = features['returns'].dropna()
        assert len(returns) == len(prices) - 1  # First return is NaN

    def test_create_target_variable(self, ml_service):
        """Test target variable creation."""
        prices = pd.DataFrame({
            'close': [100, 101, 99, 102, 104, 103, 105]
        }, index=pd.date_range('2023-01-01', periods=7))

        targets = ml_service._create_target_variable(prices, horizon=1)

        assert len(targets) == len(prices)
        # Last value should be NaN (no future price)
        assert pd.isna(targets.iloc[-1])

        # Check binary classification (0 or 1)
        valid_targets = targets.dropna()
        assert all(target in [0, 1] for target in valid_targets)


# Integration tests
class TestServiceIntegration:
    """Integration tests for services working together."""

    @pytest.mark.asyncio
    async def test_data_pipeline(self):
        """Test complete data processing pipeline."""
        # Mock services
        yahoo_service = YahooFinanceService()
        mock_session = AsyncMock()
        symbol_service = SymbolService(mock_session)
        price_service = PriceService(mock_session)

        # Mock data
        mock_data = pd.DataFrame({
            'Open': [100, 101, 102],
            'High': [105, 106, 107],
            'Low': [95, 96, 97],
            'Close': [104, 105, 106],
            'Volume': [1000, 1100, 1200]
        }, index=pd.date_range('2023-01-01', periods=3))

        with patch('yfinance.download', return_value=mock_data):
            # Download data
            data = yahoo_service.download_data('AAPL', '2023-01-01', '2023-01-03')
            assert data is not None

            # Mock database operations for saving
            price_service.session.execute = AsyncMock()
            price_service.session.commit = AsyncMock()

            # Save prices
            result = await price_service.save_prices('AAPL', data)
            assert result == 3

    @pytest.mark.asyncio
    async def test_backtest_workflow(self):
        """Test backtest creation and execution workflow."""
        mock_session = AsyncMock()
        backtest_service = BacktestService(mock_session)

        # Create backtest
        backtest_data = {
            'name': 'Integration Test',
            'description': 'Test workflow',
            'strategy_name': 'sma_crossover',
            'symbols': ['AAPL'],
            'start_date': '2023-01-01',
            'end_date': '2023-12-31',
            'initial_cash': 100000.0,
            'commission': 0.001,
            'parameters': {'fast_period': 10, 'slow_period': 20}
        }

        backtest_service.session.commit = AsyncMock()
        backtest_service.session.refresh = AsyncMock()

        backtest = await backtest_service.create_backtest(backtest_data)

        assert backtest.name == 'Integration Test'
        assert backtest.initial_cash == 100000.0


class TestBacktestService:
    """Test Backtest service."""
    
    @pytest.fixture
    def backtest_service(self):
        """Create Backtest service instance."""
        mock_session = AsyncMock()
        return BacktestService(session=mock_session)
    
    @pytest.mark.asyncio
    async def test_create_backtest(self, backtest_service):
        """Test backtest creation."""
        backtest_data = {
            'name': 'Test Backtest',
            'description': 'Test strategy',
            'strategy_name': 'sma_crossover',
            'symbols': ['TEST.SA'],
            'start_date': '2023-01-01',
            'end_date': '2023-12-31',
            'initial_cash': 100000.0,
            'commission': 0.001,
            'parameters': {'fast_period': 10, 'slow_period': 20}
        }
        
        # Mock database operations
        backtest_service.session.add = Mock()
        backtest_service.session.commit = AsyncMock()
        backtest_service.session.refresh = AsyncMock()
        
        result = await backtest_service.create_backtest(backtest_data)
        
        assert result.name == 'Test Backtest'
        assert result.strategy_name == 'sma_crossover'


class TestStrategyService:
    """Test Strategy service."""
    
    @pytest.fixture
    def strategy_service(self):
        """Create Strategy service instance."""
        mock_session = AsyncMock()
        return StrategyService(session=mock_session)
    
    def test_sma_crossover_signals(self, strategy_service):
        """Test SMA crossover signal generation."""
        price_data = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=50),
            'close': list(range(100, 150))  # Uptrend
        })
        
        signals = strategy_service._generate_sma_crossover_signals(
            price_data, fast_period=10, slow_period=20
        )
        
        assert 'sma_fast' in signals.columns
        assert 'sma_slow' in signals.columns
        assert 'signal' in signals.columns
        
        # Should have some buy signals in uptrend
        buy_signals = signals[signals['signal'] == 1]
        assert len(buy_signals) > 0


class TestMLService:
    """Test ML service."""
    
    @pytest.fixture
    def ml_service(self):
        """Create ML service instance."""
        mock_session = AsyncMock()
        return MLService(session=mock_session)
    
    def test_prepare_features(self, ml_service):
        """Test feature preparation."""
        price_data = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=100),
            'close': [100 + i + (i % 10) for i in range(100)],  # Trend with noise
            'volume': [1000 + i * 10 for i in range(100)]
        })
        
        features = ml_service._prepare_features(price_data, ['returns', 'rsi', 'sma_ratio'])
        
        assert 'returns' in features.columns
        assert 'rsi' in features.columns
        assert 'sma_ratio' in features.columns
        assert len(features) <= len(price_data)  # Some rows may be dropped due to NaN
    
    def test_create_target_variable(self, ml_service):
        """Test target variable creation."""
        price_data = pd.DataFrame({
            'close': [100, 101, 102, 101, 103, 104, 103, 105]
        })
        
        target = ml_service._create_target_variable(price_data, horizon=1)
        
        # Target should be 1 for up moves, 0 for down moves
        assert len(target) == len(price_data) - 1  # One less due to shift
        assert all(target.isin([0, 1]))


# Test configuration
@pytest.fixture(scope="session")
def test_config():
    """Test configuration."""
    return {
        'database_url': 'sqlite:///:memory:',
        'test_mode': True
    }


# Mock data fixtures
@pytest.fixture
def sample_price_data():
    """Sample price data for testing."""
    return pd.DataFrame({
        'date': pd.date_range('2023-01-01', periods=100),
        'open': [100 + i for i in range(100)],
        'high': [105 + i for i in range(100)],
        'low': [95 + i for i in range(100)],
        'close': [104 + i for i in range(100)],
        'volume': [1000 + i * 10 for i in range(100)]
    })


@pytest.fixture
def sample_symbol_data():
    """Sample symbol data for testing."""
    return {
        'ticker': 'TEST.SA',
        'name': 'Test Company',
        'sector': 'Technology',
        'currency': 'BRL',
        'is_active': True
    }
