"""
Trading strategies package for Backtrader integration.
"""

from .base import BaseStrategy, StrategyMixin, RiskManagement
from .ml_enhanced_base import MLEnhancedStrategy
from .trend_following import (
    SMACrossStrategy,
    BreakoutStrategy,
    MomentumStrategy,
    DonchianStrategy
)
from .mean_reversion import MeanReversionStrategy
from .ml_strategy import MLStrategy
from .ml_trend_strategy import MLTrendStrategy

__all__ = [
    "BaseStrategy",
    "StrategyMixin",
    "RiskManagement",
    "MLEnhancedStrategy",
    "SMACrossStrategy",
    "BreakoutStrategy",
    "MomentumStrategy",
    "DonchianStrategy",
    "MeanReversionStrategy",
    "MLStrategy",
    "MLTrendStrategy"
]
