"""
Trading strategies package for Backtrader integration.
"""

from .base import BaseStrategy, StrategyMixin, RiskManagement
from .trend_following import (
    SMACrossStrategy,
    BreakoutStrategy,
    MomentumStrategy,
    DonchianStrategy
)
from .mean_reversion import MeanReversionStrategy
from .ml_strategy import MLStrategy

__all__ = [
    "BaseStrategy",
    "StrategyMixin",
    "RiskManagement",
    "SMACrossStrategy",
    "BreakoutStrategy",
    "MomentumStrategy",
    "DonchianStrategy",
    "MeanReversionStrategy",
    "MLStrategy"
]
