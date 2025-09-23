"""
Models module - Import all models for SQLAlchemy discovery.
"""

# Import base classes
from app.models.base import Base, BaseModel, AuditableModel

# Import data models
from app.models.data_models import (
    Symbol,
    Price,
    Indicator,
)

# Import backtest models
from app.models.backtest_models import (
    Backtest,
    Trade,
    DailyPosition,
    Metric,
    BacktestStatus,
    StrategyType,
)

# Import job models
from app.models.job_models import (
    JobRun,
)

# Export all models for easy import
__all__ = [
    # Base classes
    "Base",
    "BaseModel",

    # Data models
    "Symbol",
    "Price",
    "Indicator",

    # Backtest models
    "Backtest",
    "Trade",
    "DailyPosition",
    "Metric",
    "BacktestStatus",
    "StrategyType",

    # Job models
    "JobRun",
]
