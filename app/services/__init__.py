"""
Services package for the Trading Backtest API.

This package contains all business logic services.
"""

# Base services and exceptions
from app.services.base import (
    BaseService,
    BaseRepository,
    ServiceException,
    DataServiceException,
    BacktestServiceException,
    StrategyServiceException,
    MLServiceException,
    ValidationException,
    NotFoundError,
    DuplicateError,
    ExternalAPIError,
    CacheService,
    ServiceRegistry,
    cache_service,
    service_registry
)

# Data services
from app.services.data_service import (
    SymbolRepository,
    PriceRepository,
    IndicatorRepository,
    YahooFinanceService,
    SymbolService,
    PriceService,
    IndicatorService
)

# Backtest services
from app.services.backtest_service import (
    BacktestRepository,
    TradeRepository,
    DailyPositionRepository,
    MetricRepository,
    BacktraderStrategy,
    BacktestEngine,
    ResultCalculator,
    BacktestManager
)

# Strategy services
from app.services.strategy_service import (
    SignalType,
    TradingSignal,
    RiskManager,
    SignalGenerator,
    StrategyFactory
)

# ML services
from app.services.ml_service import (
    FeatureEngineer,
    ModelTrainer,
    ModelPredictor
)

# Export all services
__all__ = [
    # Base services
    "BaseService",
    "BaseRepository",
    "ServiceException",
    "DataServiceException",
    "BacktestServiceException",
    "StrategyServiceException",
    "MLServiceException",
    "ValidationException",
    "NotFoundError",
    "DuplicateError",
    "ExternalAPIError",
    "CacheService",
    "ServiceRegistry",
    "cache_service",
    "service_registry",

    # Data services
    "SymbolRepository",
    "PriceRepository",
    "IndicatorRepository",
    "YahooFinanceService",
    "SymbolService",
    "PriceService",
    "IndicatorService",

    # Backtest services
    "BacktestRepository",
    "TradeRepository",
    "DailyPositionRepository",
    "MetricRepository",
    "BacktraderStrategy",
    "BacktestEngine",
    "ResultCalculator",
    "BacktestManager",

    # Strategy services
    "SignalType",
    "TradingSignal",
    "RiskManager",
    "SignalGenerator",
    "StrategyFactory",

    # ML services
    "FeatureEngineer",
    "ModelTrainer",
    "ModelPredictor",
]


def register_services():
    """Register all services in the service registry."""

    # Register core services
    service_registry.register("cache", cache_service)

    # Data services would be registered here with dependency injection
    # Example:
    # service_registry.register("symbol_service", SymbolService())
    # service_registry.register("price_service", PriceService())

    # This would typically be called during application startup


def get_service_info() -> dict:
    """Get information about available services."""
    return {
        "data_services": [
            "YahooFinanceService",
            "SymbolService",
            "PriceService",
            "IndicatorService"
        ],
        "backtest_services": [
            "BacktestEngine",
            "BacktestManager",
            "ResultCalculator"
        ],
        "strategy_services": [
            "RiskManager",
            "SignalGenerator",
            "StrategyFactory"
        ],
        "ml_services": [
            "FeatureEngineer",
            "ModelTrainer",
            "ModelPredictor"
        ],
        "repositories": [
            "SymbolRepository",
            "PriceRepository",
            "IndicatorRepository",
            "BacktestRepository",
            "TradeRepository",
            "DailyPositionRepository",
            "MetricRepository"
        ]
    }
