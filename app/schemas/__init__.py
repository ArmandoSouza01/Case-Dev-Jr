"""
Schemas package for the Trading Backtest API.

This package contains all Pydantic schemas for request/response validation.
"""

# Base schemas
from app.schemas.base import (
    SchemaBase,
    IDMixin,
    DateTimeMixin,
    PaginationParams,
    PaginationMeta,
    PaginatedResponse,
    ErrorDetail,
    ErrorResponse,
    SuccessResponse,
    HealthResponse,
)

# Backtest schemas
from app.schemas.backtest_schemas import (
    BacktestStatus,
    StrategyType,
    TimeFrame,
    BacktestCreate,
    BacktestSummary,
    BacktestListResponse,
    TradeResult,
    DailyPosition,
    BacktestMetrics,
    EquityCurvePoint,
    BacktestResponse,
    BacktestRunRequest,
)

# Data schemas
from app.schemas.data_schemas import (
    DataSource,
    SymbolCreate,
    SymbolResponse,
    SymbolListResponse,
    PriceData,
    PriceDataResponse,
    PriceListResponse,
    IndicatorData,
    IndicatorResponse,
    IndicatorListResponse,
    DataSyncRequest,
    DataUpdateRequest,
    DataSyncResponse,
)

# Strategy schemas
from app.schemas.strategy_schemas import (
    MLModelType,
    TechnicalIndicator,
    SMACrossParams,
    BreakoutParams,
    MomentumParams,
    MLFilterParams,
    MeanReversionParams,
    StrategyParams,
    StrategyConfig,
)

# Result schemas
from app.schemas.result_schemas import (
    TradeSide,
    TradeStatus,
    TradeSchema,
    TradeListResponse,
    DailyPositionSchema,
    DailyPositionListResponse,
    MetricsSchema,
    EquityCurvePoint,
    BacktestResultsSummary,
)

# Export all schemas
__all__ = [
    # Base schemas
    "SchemaBase",
    "IDMixin",
    "DateTimeMixin",
    "PaginationParams",
    "PaginationMeta",
    "PaginatedResponse",
    "ErrorDetail",
    "ErrorResponse",
    "SuccessResponse",
    "HealthResponse",

    # Backtest schemas
    "BacktestStatus",
    "StrategyType",
    "TimeFrame",
    "BacktestCreate",
    "BacktestSummary",
    "BacktestListResponse",
    "TradeResult",
    "DailyPosition",
    "BacktestMetrics",
    "EquityCurvePoint",
    "BacktestResponse",
    "BacktestRunRequest",

    # Data schemas
    "DataSource",
    "SymbolCreate",
    "SymbolResponse",
    "SymbolListResponse",
    "PriceData",
    "PriceDataResponse",
    "PriceListResponse",
    "IndicatorData",
    "IndicatorResponse",
    "IndicatorListResponse",
    "DataSyncRequest",
    "DataUpdateRequest",
    "DataSyncResponse",

    # Strategy schemas
    "MLModelType",
    "TechnicalIndicator",
    "SMACrossParams",
    "BreakoutParams",
    "MomentumParams",
    "MLFilterParams",
    "MeanReversionParams",
    "StrategyParams",
    "StrategyConfig",

    # Result schemas
    "TradeSide",
    "TradeStatus",
    "TradeSchema",
    "TradeListResponse",
    "DailyPositionSchema",
    "DailyPositionListResponse",
    "MetricsSchema",
    "EquityCurvePoint",
    "BacktestResultsSummary",
]
