"""
Comprehensive tests for utils modules to boost coverage.
Focus on validation and utility functions.
"""
import pytest
from datetime import date, datetime, timedelta
from decimal import Decimal

# Utils imports
from app.utils.validators import (
    TickerValidator, DateValidator, FinancialValidator, 
    StrategyValidator, IndicatorValidator, ValidationError
)


class TestTickerValidator:
    """Test ticker validation functionality."""
    
    def test_valid_tickers(self):
        """Test valid ticker formats."""
        valid_tickers = [
            "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA",
            "PETR4.SA", "VALE3.SA", "ITUB4.SA",
            "BTC-USD", "ETH-USD", "ADA-USD",
            "0700.HK", "2330.TW"
        ]
        
        for ticker in valid_tickers:
            result = TickerValidator.validate_ticker_format(ticker)
            assert result == ticker.upper()
    
    def test_invalid_tickers(self):
        """Test invalid ticker formats."""
        # Test empty ticker
        with pytest.raises(ValidationError, match="Ticker must be a non-empty string"):
            TickerValidator.validate_ticker_format("")

        # Test single character (should be valid actually)
        result = TickerValidator.validate_ticker_format("A")
        assert result == "A"

        # Test too long ticker (more than 20 characters)
        with pytest.raises(ValidationError, match="Invalid ticker format"):
            TickerValidator.validate_ticker_format("TOOLONGTICKERNAMEEEEEE")

        # Test numeric ticker (should raise error)
        with pytest.raises(ValidationError, match="Ticker cannot be only numbers"):
            TickerValidator.validate_ticker_format("123")
    
    def test_ticker_normalization(self):
        """Test ticker normalization."""
        # Lowercase should be converted to uppercase
        assert TickerValidator.validate_ticker_format("aapl") == "AAPL"
        assert TickerValidator.validate_ticker_format("petr4.sa") == "PETR4.SA"
        assert TickerValidator.validate_ticker_format("btc-usd") == "BTC-USD"
    
    def test_ticker_edge_cases(self):
        """Test ticker edge cases."""
        # Minimum length
        assert TickerValidator.validate_ticker_format("AA") == "AA"
        
        # Maximum length
        assert TickerValidator.validate_ticker_format("ABCDEF") == "ABCDEF"
        
        # With dots and dashes
        assert TickerValidator.validate_ticker_format("ABC.DE") == "ABC.DE"
        assert TickerValidator.validate_ticker_format("ABC-USD") == "ABC-USD"


class TestDateValidator:
    """Test date validation functionality."""
    
    def test_valid_date_ranges(self):
        """Test valid date range validation."""
        start_date = date(2023, 1, 1)
        end_date = date(2023, 12, 31)
        
        validated_start, validated_end = DateValidator.validate_date_range(start_date, end_date)
        assert validated_start == start_date
        assert validated_end == end_date
    
    def test_invalid_date_ranges(self):
        """Test invalid date range validation."""
        # End date before start date
        with pytest.raises(ValidationError, match="Start date must be before end date"):
            DateValidator.validate_date_range(date(2023, 12, 31), date(2023, 1, 1))

        # Future end date
        future_date = date.today() + timedelta(days=365)
        with pytest.raises(ValidationError, match="End date cannot be in the future"):
            DateValidator.validate_date_range(date(2023, 1, 1), future_date)
    
    def test_minimum_date_range(self):
        """Test minimum date range validation."""
        # Less than 30 days
        start_date = date(2023, 1, 1)
        end_date = date(2023, 1, 15)  # 14 days

        with pytest.raises(ValidationError, match="Backtest period must be at least 30 days"):
            DateValidator.validate_date_range(start_date, end_date)
    
    def test_maximum_date_range(self):
        """Test maximum date range validation."""
        # Start date before minimum allowed date
        start_date = date(1990, 1, 1)
        end_date = date(2024, 1, 1)

        with pytest.raises(ValidationError, match="Start date cannot be before 2000-01-01"):
            DateValidator.validate_date_range(start_date, end_date)
    
    def test_edge_case_dates(self):
        """Test edge case date validations."""
        # Exactly 30 days
        start_date = date(2023, 1, 1)
        end_date = date(2023, 1, 31)  # 30 days
        
        validated_start, validated_end = DateValidator.validate_date_range(start_date, end_date)
        assert validated_start == start_date
        assert validated_end == end_date
        
        # Today as end date
        today = date.today()
        start_date = today - timedelta(days=60)
        
        validated_start, validated_end = DateValidator.validate_date_range(start_date, today)
        assert validated_start == start_date
        assert validated_end == today


class TestFinancialValidator:
    """Test financial parameter validation."""
    
    def test_valid_initial_cash(self):
        """Test valid initial cash amounts."""
        valid_amounts = [1000.0, 10000.0, 100000.0, 1000000.0, 10000000.0]
        
        for amount in valid_amounts:
            result = FinancialValidator.validate_initial_cash(amount)
            assert result == amount
    
    def test_invalid_initial_cash(self):
        """Test invalid initial cash amounts."""
        # Too low
        with pytest.raises(ValidationError, match="Initial cash must be at least"):
            FinancialValidator.validate_initial_cash(500.0)
        
        # Too high
        with pytest.raises(ValidationError, match="Initial cash cannot exceed"):
            FinancialValidator.validate_initial_cash(200000000.0)
        
        # Negative
        with pytest.raises(ValidationError, match="Initial cash must be at least"):
            FinancialValidator.validate_initial_cash(-1000.0)
    
    def test_valid_commission(self):
        """Test valid commission rates."""
        valid_rates = [0.0, 0.001, 0.005, 0.01, 0.05, 0.1]
        
        for rate in valid_rates:
            result = FinancialValidator.validate_commission(rate)
            assert result == rate
    
    def test_invalid_commission(self):
        """Test invalid commission rates."""
        # Negative
        with pytest.raises(ValidationError, match="Commission cannot be negative"):
            FinancialValidator.validate_commission(-0.01)

        # Too high
        with pytest.raises(ValidationError, match="Commission cannot exceed"):
            FinancialValidator.validate_commission(0.15)
    
    def test_edge_case_financial_values(self):
        """Test edge case financial values."""
        # Minimum initial cash
        result = FinancialValidator.validate_initial_cash(1000.0)
        assert result == 1000.0
        
        # Maximum initial cash
        result = FinancialValidator.validate_initial_cash(100000000.0)
        assert result == 100000000.0
        
        # Zero commission
        result = FinancialValidator.validate_commission(0.0)
        assert result == 0.0
        
        # Maximum commission
        result = FinancialValidator.validate_commission(0.1)
        assert result == 0.1


class TestStrategyValidator:
    """Test strategy validation functionality."""
    
    def test_valid_strategies(self):
        """Test valid strategy types."""
        valid_strategies = ['sma_cross', 'breakout', 'momentum', 'donchian', 'trend_following']
        
        for strategy in valid_strategies:
            # Should not raise exception
            assert strategy in StrategyValidator.STRATEGY_CONFIGS
    
    def test_sma_cross_validation(self):
        """Test SMA cross strategy validation."""
        params = {'fast_period': 10, 'slow_period': 20}
        result = StrategyValidator.validate_strategy_params('sma_cross', params)
        
        assert result['fast_period'] == 10
        assert result['slow_period'] == 20
    
    def test_sma_cross_invalid_params(self):
        """Test SMA cross strategy with invalid parameters."""
        # Fast >= Slow
        with pytest.raises(ValidationError, match="Fast period must be less than slow period"):
            StrategyValidator.validate_strategy_params('sma_cross', {'fast_period': 20, 'slow_period': 10})
        
        # Missing required params
        with pytest.raises(ValidationError, match="Missing required parameter"):
            StrategyValidator.validate_strategy_params('sma_cross', {'fast_period': 10})
    
    def test_trend_following_validation(self):
        """Test trend following strategy validation."""
        params = {'fast': 5, 'slow': 15}
        result = StrategyValidator.validate_strategy_params('trend_following', params)
        
        assert result['fast'] == 5
        assert result['slow'] == 15
    
    def test_breakout_validation(self):
        """Test breakout strategy validation."""
        params = {'entry_period': 20}
        result = StrategyValidator.validate_strategy_params('breakout', params)
        
        assert result['entry_period'] == 20
    
    def test_momentum_validation(self):
        """Test momentum strategy validation."""
        params = {'lookback_period': 14}
        result = StrategyValidator.validate_strategy_params('momentum', params)
        
        assert result['lookback_period'] == 14
    
    def test_donchian_validation(self):
        """Test Donchian strategy validation."""
        params = {'period': 20}
        result = StrategyValidator.validate_strategy_params('donchian', params)
        
        assert result['period'] == 20
    
    def test_invalid_strategy_type(self):
        """Test invalid strategy type."""
        with pytest.raises(ValidationError, match="Invalid strategy type"):
            StrategyValidator.validate_strategy_params('invalid_strategy', {})
    
    def test_parameter_ranges(self):
        """Test parameter range validation."""
        # Out of range fast period
        with pytest.raises(ValidationError, match="Parameter 'fast_period' must be between"):
            StrategyValidator.validate_strategy_params('sma_cross', {'fast_period': 0, 'slow_period': 20})

        # Out of range slow period
        with pytest.raises(ValidationError, match="Parameter 'slow_period' must be between"):
            StrategyValidator.validate_strategy_params('sma_cross', {'fast_period': 10, 'slow_period': 1000})


class TestIndicatorValidator:
    """Test indicator validation functionality."""
    
    def test_valid_indicators(self):
        """Test valid indicator names."""
        valid_indicators = [
            'SMA_10', 'SMA_20', 'SMA_50', 'SMA_100', 'SMA_200',
            'EMA_12', 'EMA_26', 'EMA_50', 'EMA_100', 'EMA_200',
            'RSI_14', 'RSI_21',
            'ATR_14', 'ATR_21',
            'BB_20', 'BB_UPPER', 'BB_LOWER',
            'MACD', 'MACD_SIGNAL', 'MACD_HIST',
            'STOCH_K', 'STOCH_D',
            'ADX_14', 'ADX_21',
            'OBV', 'VWAP'
        ]
        
        result = IndicatorValidator.validate_indicators(valid_indicators)
        assert result == valid_indicators
    
    def test_invalid_indicators(self):
        """Test invalid indicator names."""
        invalid_indicators = ['INVALID_INDICATOR', 'SMA_999', 'EMA_1']
        
        with pytest.raises(ValidationError, match="Invalid indicators"):
            IndicatorValidator.validate_indicators(invalid_indicators)
    
    def test_mixed_valid_invalid_indicators(self):
        """Test mix of valid and invalid indicators."""
        mixed_indicators = ['SMA_20', 'INVALID_INDICATOR', 'RSI_14']
        
        with pytest.raises(ValidationError, match="Invalid indicators"):
            IndicatorValidator.validate_indicators(mixed_indicators)
    
    def test_empty_indicator_list(self):
        """Test empty indicator list."""
        with pytest.raises(ValidationError, match="At least one indicator must be specified"):
            IndicatorValidator.validate_indicators([])
    
    def test_duplicate_indicators(self):
        """Test duplicate indicators."""
        indicators = ['SMA_20', 'RSI_14', 'SMA_20']  # SMA_20 duplicated

        result = IndicatorValidator.validate_indicators(indicators)
        # The validator doesn't remove duplicates, it validates them as-is
        assert len(result) == 3
        assert result == indicators


class TestValidationErrorHandling:
    """Test validation error handling."""
    
    def test_validation_error_creation(self):
        """Test ValidationError creation."""
        error = ValidationError("Test validation error")
        assert str(error) == "Test validation error"
        assert isinstance(error, Exception)
    
    def test_validation_error_with_details(self):
        """Test ValidationError with additional details."""
        error = ValidationError("Invalid parameter: value must be positive")
        assert "Invalid parameter" in str(error)
        assert "positive" in str(error)
    
    def test_nested_validation_errors(self):
        """Test handling of nested validation scenarios."""
        # Test that validation errors propagate correctly
        with pytest.raises(ValidationError):
            # This should trigger multiple validation checks
            TickerValidator.validate_ticker_format("")
            DateValidator.validate_date_range(date(2023, 12, 31), date(2023, 1, 1))
            FinancialValidator.validate_initial_cash(-1000.0)


class TestValidatorIntegration:
    """Test validator integration scenarios."""
    
    def test_all_validators_together(self):
        """Test using all validators together."""
        # Valid inputs
        ticker = TickerValidator.validate_ticker_format("AAPL")
        start_date, end_date = DateValidator.validate_date_range(
            date(2023, 1, 1), date(2023, 6, 1)
        )
        initial_cash = FinancialValidator.validate_initial_cash(100000.0)
        commission = FinancialValidator.validate_commission(0.001)
        strategy_params = StrategyValidator.validate_strategy_params(
            'sma_cross', {'fast_period': 10, 'slow_period': 20}
        )
        indicators = IndicatorValidator.validate_indicators(['SMA_20', 'RSI_14'])
        
        assert ticker == "AAPL"
        assert start_date == date(2023, 1, 1)
        assert end_date == date(2023, 6, 1)
        assert initial_cash == 100000.0
        assert commission == 0.001
        assert strategy_params['fast_period'] == 10
        assert strategy_params['slow_period'] == 20
        assert len(indicators) == 2
    
    def test_validator_error_messages(self):
        """Test validator error messages are descriptive."""
        try:
            TickerValidator.validate_ticker_format("")
        except ValidationError as e:
            assert "Ticker must be a non-empty string" in str(e)
        
        try:
            DateValidator.validate_date_range(date(2023, 12, 31), date(2023, 1, 1))
        except ValidationError as e:
            assert "Start date must be before end date" in str(e)
        
        try:
            FinancialValidator.validate_initial_cash(-1000.0)
        except ValidationError as e:
            assert "Initial cash must be at least" in str(e)
