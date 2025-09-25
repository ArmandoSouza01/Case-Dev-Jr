"""
Validation utilities for trading backtest API.

This module contains custom validators and validation functions used across
the application to ensure data integrity and prevent invalid inputs.
"""
import re
from datetime import datetime, date, timedelta
from typing import Dict, Any, List, Optional, Set
from decimal import Decimal


class ValidationError(ValueError):
    """Custom validation error for more specific error handling."""
    pass


class TickerValidator:
    """Validator for stock ticker symbols."""
    
    # Common ticker patterns
    US_PATTERN = re.compile(r'^[A-Z]{1,5}$')  # US stocks: AAPL, MSFT, GOOGL
    CRYPTO_PATTERN = re.compile(r'^[A-Z]{3,10}-USD$')  # Crypto: BTC-USD, ETH-USD
    BRAZILIAN_PATTERN = re.compile(r'^[A-Z]{4}[0-9]{1,2}\.SA$')  # Brazilian: PETR4.SA, VALE3.SA
    INTERNATIONAL_PATTERN = re.compile(r'^[A-Z0-9]{1,10}\.[A-Z]{1,3}$')  # International: 0700.HK
    
    # Known valid exchanges
    VALID_EXCHANGES = {
        'NASDAQ', 'NYSE', 'AMEX',  # US
        'LSE', 'LON',  # London
        'TSE', 'TYO',  # Tokyo
        'B3', 'SA',   # Brazil
        'HKG', 'HK',  # Hong Kong
        'FRA', 'ETR', # Frankfurt
        'EPA', 'PAR', # Paris
        'AMS',        # Amsterdam
        'SWX',        # Swiss
        'TSX',        # Toronto
    }
    
    @classmethod
    def validate_ticker_format(cls, ticker: str) -> str:
        """
        Validate ticker format and return normalized ticker.
        
        Args:
            ticker: Raw ticker string
            
        Returns:
            Normalized ticker string
            
        Raises:
            ValidationError: If ticker format is invalid
        """
        if not ticker or not isinstance(ticker, str):
            raise ValidationError("Ticker must be a non-empty string")

        # Normalize and return uppercase ticker
        ticker = ticker.strip().upper()
        
        # Check against known patterns
        if (cls.US_PATTERN.match(ticker) or 
            cls.CRYPTO_PATTERN.match(ticker) or
            cls.BRAZILIAN_PATTERN.match(ticker) or
            cls.INTERNATIONAL_PATTERN.match(ticker)):
            return ticker
        
        # If no pattern matches, check for basic validity
        if not re.match(r'^[A-Z0-9.-]{1,20}$', ticker):
            raise ValidationError(
                f"Invalid ticker format: {ticker}. "
                "Ticker must contain only uppercase letters, numbers, dots, and hyphens"
            )

        # Additional checks for edge cases
        if ticker.isdigit():
            raise ValidationError(f"Ticker cannot be only numbers: {ticker}")

        if len(ticker) > 20:
            raise ValidationError(f"Ticker too long: {ticker}. Maximum 20 characters allowed")

        return ticker
    
    @classmethod
    def extract_exchange_from_ticker(cls, ticker: str) -> Optional[str]:
        """Extract exchange suffix from ticker if present."""
        if '.' in ticker:
            parts = ticker.split('.')
            if len(parts) == 2:
                exchange_suffix = parts[1]
                if exchange_suffix in cls.VALID_EXCHANGES:
                    return exchange_suffix
        return None


class DateValidator:
    """Validator for date ranges and date-related constraints."""
    
    MIN_DATE = date(2000, 1, 1)  # Minimum allowed date
    MAX_FUTURE_DAYS = 0  # No future dates allowed
    MIN_BACKTEST_DAYS = 30  # Minimum backtest period
    MAX_BACKTEST_YEARS = 25  # Maximum backtest period
    
    @classmethod
    def validate_date_range(cls, start_date: date, end_date: date, 
                          context: str = "backtest") -> tuple[date, date]:
        """
        Validate date range for backtests or data requests.
        
        Args:
            start_date: Start date
            end_date: End date
            context: Context for error messages (e.g., "backtest", "data_sync")
            
        Returns:
            Tuple of validated (start_date, end_date)
            
        Raises:
            ValidationError: If date range is invalid
        """
        today = date.today()
        
        # Basic date validation
        if start_date >= end_date:
            raise ValidationError(f"Start date must be before end date for {context}")
        
        # Check minimum date
        if start_date < cls.MIN_DATE:
            raise ValidationError(
                f"Start date cannot be before {cls.MIN_DATE} for {context}"
            )
        
        # Check future dates
        max_date = today + timedelta(days=cls.MAX_FUTURE_DAYS)
        if end_date > max_date:
            raise ValidationError(f"End date cannot be in the future for {context}. End date: {end_date}, Today: {today}")
        
        # Check minimum period for backtests
        if context == "backtest":
            period_days = (end_date - start_date).days
            if period_days < cls.MIN_BACKTEST_DAYS:
                raise ValidationError(
                    f"Backtest period must be at least {cls.MIN_BACKTEST_DAYS} days. "
                    f"Current period: {period_days} days"
                )
            
            # Check maximum period
            if period_days > (cls.MAX_BACKTEST_YEARS * 365):
                raise ValidationError(
                    f"Backtest period cannot exceed {cls.MAX_BACKTEST_YEARS} years. "
                    f"Current period: {period_days / 365:.1f} years"
                )
        
        return start_date, end_date


class FinancialValidator:
    """Validator for financial parameters."""
    
    MIN_INITIAL_CASH = 1000.0  # Minimum $1,000
    MAX_INITIAL_CASH = 100_000_000.0  # Maximum $100M
    MIN_COMMISSION = 0.0  # Free trading
    MAX_COMMISSION = 0.1  # 10% max commission
    
    @classmethod
    def validate_initial_cash(cls, cash: float) -> float:
        """Validate initial cash amount."""
        if not isinstance(cash, (int, float, Decimal)):
            raise ValidationError("Initial cash must be a number")
        
        cash = float(cash)
        
        if cash < cls.MIN_INITIAL_CASH:
            raise ValidationError(
                f"Initial cash must be at least ${cls.MIN_INITIAL_CASH:,.2f}"
            )
        
        if cash > cls.MAX_INITIAL_CASH:
            raise ValidationError(
                f"Initial cash cannot exceed ${cls.MAX_INITIAL_CASH:,.2f}"
            )
        
        return cash
    
    @classmethod
    def validate_commission(cls, commission: float) -> float:
        """Validate commission rate."""
        if not isinstance(commission, (int, float, Decimal)):
            raise ValidationError("Commission must be a number")
        
        commission = float(commission)
        
        if commission < cls.MIN_COMMISSION:
            raise ValidationError(f"Commission cannot be negative")
        
        if commission > cls.MAX_COMMISSION:
            raise ValidationError(
                f"Commission cannot exceed {cls.MAX_COMMISSION * 100}%"
            )
        
        return commission


class StrategyValidator:
    """Validator for trading strategy parameters."""
    
    # Valid strategy types and their required parameters
    STRATEGY_CONFIGS = {
        'sma_cross': {
            'required_params': ['fast_period', 'slow_period'],
            'optional_params': ['risk_per_trade'],
            'param_ranges': {
                'fast_period': (1, 100),
                'slow_period': (2, 500),
                'risk_per_trade': (0.001, 0.1)
            }
        },
        'breakout': {
            'required_params': ['entry_period'],
            'optional_params': ['exit_period', 'risk_per_trade'],
            'param_ranges': {
                'entry_period': (5, 100),
                'exit_period': (1, 50),
                'risk_per_trade': (0.001, 0.1)
            }
        },
        'momentum': {
            'required_params': ['lookback_period'],
            'optional_params': ['momentum_threshold', 'holding_period', 'risk_per_trade'],
            'param_ranges': {
                'lookback_period': (10, 252),
                'momentum_threshold': (0.01, 0.5),
                'holding_period': (1, 100),
                'risk_per_trade': (0.001, 0.1)
            }
        },
        'donchian': {
            'required_params': ['period'],
            'optional_params': ['risk_per_trade'],
            'param_ranges': {
                'period': (5, 100),
                'risk_per_trade': (0.001, 0.1)
            }
        },
        'trend_following': {
            'required_params': ['fast', 'slow'],
            'optional_params': ['risk_per_trade'],
            'param_ranges': {
                'fast': (1, 100),
                'slow': (2, 500),
                'risk_per_trade': (0.001, 0.1)
            }
        },
        'mean_reversion': {
            'required_params': ['rsi_period'],
            'optional_params': ['oversold_level', 'overbought_level', 'risk_per_trade'],
            'param_ranges': {
                'rsi_period': (5, 50),
                'oversold_level': (10, 40),
                'overbought_level': (60, 90),
                'risk_per_trade': (0.001, 0.1)
            }
        }
    }
    
    @classmethod
    def validate_strategy_params(cls, strategy_type: str, 
                                params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate strategy parameters based on strategy type.
        
        Args:
            strategy_type: Type of strategy
            params: Strategy parameters dictionary
            
        Returns:
            Validated parameters dictionary
            
        Raises:
            ValidationError: If parameters are invalid
        """
        if strategy_type not in cls.STRATEGY_CONFIGS:
            valid_strategies = list(cls.STRATEGY_CONFIGS.keys())
            raise ValidationError(
                f"Invalid strategy type: {strategy_type}. "
                f"Valid strategies: {valid_strategies}"
            )
        
        config = cls.STRATEGY_CONFIGS[strategy_type]

        # Allow common aliases for parameters (backwards compatibility)
        PARAM_ALIASES = {
            'sma_cross': {
                'fast_period': ['fast'],
                'slow_period': ['slow']
            },
            'trend_following': {
                'fast': ['fast_period'],
                'slow': ['slow_period']
            },
            'breakout': {
                'entry_period': ['period'],
                'exit_period': []
            },
            'donchian': {
                'period': ['entry_period']
            },
            'momentum': {
                'lookback_period': ['lookback']
            },
            'mean_reversion': {
                'rsi_period': ['period'],
                'oversold_level': ['oversold'],
                'overbought_level': ['overbought']
            }
        }

        aliases = PARAM_ALIASES.get(strategy_type, {})

        validated_params = {}

        def _get_param_value(name):
            # Try canonical name first
            if name in params:
                return params[name]
            # Then try aliases
            for alias in aliases.get(name, []):
                if alias in params:
                    return params[alias]
            return None

        # Check required parameters (allow aliases)
        for param in config['required_params']:
            value = _get_param_value(param)
            if value is None:
                # Last resort: if strategy_type uses different canonical names (e.g., trend_following vs sma_cross)
                # try to find any reasonable equivalent key in params
                # This avoids brittle failures when tests use slightly different naming.
                # Search for a case-insensitive match
                for k in params.keys():
                    if k.lower() == param.lower():
                        value = params[k]
                        break

            if value is None:
                raise ValidationError(
                    f"Missing required parameter '{param}' for strategy '{strategy_type}'"
                )

            validated_params[param] = value

        # Check optional parameters (also allow aliases)
        for param in config.get('optional_params', []):
            value = _get_param_value(param)
            if value is not None:
                validated_params[param] = value

        # Validate parameter ranges
        for param, value in list(validated_params.items()):
            if param in config.get('param_ranges', {}):
                min_val, max_val = config['param_ranges'][param]
                if not isinstance(value, (int, float)):
                    raise ValidationError(f"Parameter '{param}' must be a number")
                if not (min_val <= value <= max_val):
                    raise ValidationError(
                        f"Parameter '{param}' must be between {min_val} and {max_val}. Got: {value}"
                    )

        # Strategy-specific validations (handle both naming conventions)
        # SMA crossover / trend following: ensure fast < slow
        fast = None
        slow = None
        if 'fast_period' in validated_params and 'slow_period' in validated_params:
            fast = validated_params['fast_period']
            slow = validated_params['slow_period']
        elif 'fast' in validated_params and 'slow' in validated_params:
            fast = validated_params['fast']
            slow = validated_params['slow']

        if fast is not None and slow is not None:
            if not isinstance(fast, (int, float)) or not isinstance(slow, (int, float)):
                raise ValidationError("Fast/slow parameters must be numeric")
            if fast >= slow:
                raise ValidationError(
                    "Fast period must be less than slow period for SMA/Trend strategy"
                )

        return validated_params


class IndicatorValidator:
    """Validator for technical indicators."""
    
    VALID_INDICATORS = {
        # Simple Moving Averages
        'SMA_5', 'SMA_10', 'SMA_20', 'SMA_50', 'SMA_100', 'SMA_200',
        # Exponential Moving Averages
        'EMA_12', 'EMA_26', 'EMA_50', 'EMA_100', 'EMA_200',
        # Oscillators
        'RSI_14', 'RSI_21',
        'STOCH_K', 'STOCH_D',
        # MACD
        'MACD', 'MACD_SIGNAL', 'MACD_HIST',
        # Bollinger Bands
        'BB_20', 'BB_UPPER', 'BB_LOWER',
        # Volatility
        'ATR_14', 'ATR_21',
        # Trend
        'ADX_14', 'ADX_21',
        # Volume
        'OBV', 'VWAP'
    }
    
    @classmethod
    def validate_indicators(cls, indicators: List[str]) -> List[str]:
        """Validate list of indicator names."""
        if not indicators:
            raise ValidationError("At least one indicator must be specified")
        
        invalid_indicators = []
        for indicator in indicators:
            if indicator not in cls.VALID_INDICATORS:
                invalid_indicators.append(indicator)
        
        if invalid_indicators:
            raise ValidationError(
                f"Invalid indicators: {invalid_indicators}. "
                f"Valid indicators: {sorted(cls.VALID_INDICATORS)}"
            )
        
        return indicators
