"""
Trend following strategies for Backtrader.
"""
import backtrader as bt
from typing import Dict, Any

from .base import BaseStrategy
from .ml_enhanced_base import MLEnhancedStrategy


class SMACrossStrategy(MLEnhancedStrategy):
    """
    Simple Moving Average Crossover Strategy.

    Buys when fast SMA crosses above slow SMA.
    Sells when fast SMA crosses below slow SMA.
    """

    params = (
        ('fast_period', 10),
        ('slow_period', 30),
        ('fast', 10),  # Alias for fast_period
        ('slow', 30),  # Alias for slow_period
    )

    def __init__(self):
        super().__init__()
        # Use fast/slow aliases if provided, otherwise use fast_period/slow_period
        fast_period = getattr(self.params, 'fast', getattr(self.params, 'fast_period', 10))
        slow_period = getattr(self.params, 'slow', getattr(self.params, 'slow_period', 30))

        # Create moving averages
        self.fast_sma = bt.indicators.SimpleMovingAverage(
            self.data.close, period=fast_period
        )
        self.slow_sma = bt.indicators.SimpleMovingAverage(
            self.data.close, period=slow_period
        )

        # Create crossover signal
        self.crossover = bt.indicators.CrossOver(self.fast_sma, self.slow_sma)

        self.logger.info(
            "SMA Cross strategy initialized",
            fast_period=fast_period,
            slow_period=slow_period
        )

    def strategy_logic(self):
        """SMA crossover logic."""
        # Guard: ensure indicators have values
        if len(self.fast_sma) == 0 or len(self.slow_sma) == 0:
            return

        if not self.position:  # Not in market
            if self.crossover > 0:  # Fast SMA crosses above slow SMA
                self.log_signal("BUY", fast_sma=self.fast_sma[0], slow_sma=self.slow_sma[0])
                self.enter_long()

        else:  # In market
            if self.crossover < 0:  # Fast SMA crosses below slow SMA
                self.log_signal("SELL", fast_sma=self.fast_sma[0], slow_sma=self.slow_sma[0])
                self.exit_position()


class BreakoutStrategy(BaseStrategy):
    """
    Donchian Channel Breakout Strategy.

    Buys when price breaks above highest high of N periods.
    Sells when price breaks below lowest low of M periods.
    """

    params = (
        ('entry_period', 20),  # Period for breakout detection
        ('exit_period', 10),   # Period for exit signal
        ('period', 20),  # Alias for entry_period
        ('multiplier', 1.0),  # Multiplier parameter
    )

    def __init__(self):
        super().__init__()

        # Use period alias if provided, otherwise use entry_period
        entry_period = getattr(self.params, 'period', self.params.entry_period)

        # Donchian channels
        self.highest = bt.indicators.Highest(
            self.data.high, period=entry_period
        )
        self.lowest = bt.indicators.Lowest(
            self.data.low, period=self.params.exit_period
        )

        self.logger.info(
            "Breakout strategy initialized",
            entry_period=entry_period,
            exit_period=self.params.exit_period
        )

    def strategy_logic(self):
        """Breakout logic."""
        # Guard: ensure indicators have required history
        if len(self.highest) == 0 or len(self.lowest) == 0:
            return

        if not self.position:  # Not in market
            # Buy on breakout above highest high
            if self.data.close[0] > self.highest[-1]:
                self.log_signal(
                    "BREAKOUT BUY",
                    price=self.data.close[0],
                    highest=self.highest[-1]
                )
                self.enter_long()

        else:  # In market
            # Exit on breakdown below lowest low
            if self.data.close[0] < self.lowest[-1]:
                self.log_signal(
                    "BREAKDOWN SELL",
                    price=self.data.close[0],
                    lowest=self.lowest[-1]
                )
                self.exit_position()


class MomentumStrategy(MLEnhancedStrategy):
    """
    Momentum Strategy based on price returns.

    Buys when price momentum is above threshold.
    Sells when momentum drops below threshold.
    """

    params = (
        ('lookback_period', 60),  # Lookback period for momentum
        ('momentum_threshold', 0.02),  # 2% momentum threshold
        ('holding_period', 20),  # Maximum holding period
        ('lookback', 60),  # Alias for lookback_period
        ('rsi_period', 14),  # RSI period
        ('rsi_overbought', 70),  # RSI overbought level
        ('rsi_oversold', 30),  # RSI oversold level
    )

    def __init__(self):
        super().__init__()

        # Use lookback alias if provided, otherwise use lookback_period
        lookback_period = getattr(self.params, 'lookback', self.params.lookback_period)

        # Calculate momentum (price change over lookback period)
        # Use a simple approach to avoid division by zero
        self.momentum = bt.indicators.PercentChange(self.data.close, period=lookback_period)

        # RSI for additional confirmation
        self.rsi = bt.indicators.RelativeStrengthIndex(
            self.data.close, period=self.params.rsi_period
        )

        self.entry_bar = None

        self.logger.info(
            "Momentum strategy initialized",
            lookback_period=lookback_period,
            momentum_threshold=self.params.momentum_threshold,
            holding_period=self.params.holding_period
        )

    def strategy_logic(self):
        """Momentum logic."""
        if not self.position:  # Not in market
            # Check if momentum is above threshold and RSI is not overbought
            if (len(self.momentum) > 0 and
                self.momentum[0] > self.params.momentum_threshold and
                self.rsi[0] < self.params.rsi_overbought):

                self.log_signal(
                    "MOMENTUM BUY",
                    momentum=self.momentum[0],
                    rsi=self.rsi[0]
                )
                self.enter_long()
                self.entry_bar = len(self.data)

        else:  # In market
            # Exit conditions
            bars_held = len(self.data) - self.entry_bar if self.entry_bar else 0

            # Exit if momentum turns negative or holding period exceeded
            if (len(self.momentum) > 0 and
                (self.momentum[0] < -self.params.momentum_threshold or
                 bars_held >= self.params.holding_period)):

                self.log_signal(
                    "MOMENTUM SELL",
                    momentum=self.momentum[0],
                    bars_held=bars_held
                )
                self.exit_position()
                self.entry_bar = None


class DonchianStrategy(BaseStrategy):
    """
    Donchian Channel Strategy.

    Buys when price hits upper channel.
    Sells when price hits lower channel.
    """

    params = (
        ('period', 20),
    )

    def __init__(self):
        super().__init__()

        # Donchian channels
        self.donchian_high = bt.indicators.Highest(
            self.data.high, period=self.params.period
        )
        self.donchian_low = bt.indicators.Lowest(
            self.data.low, period=self.params.period
        )
        self.donchian_mid = (self.donchian_high + self.donchian_low) / 2.0

        self.logger.info(
            "Donchian strategy initialized",
            period=self.params.period
        )

    def strategy_logic(self):
        """Donchian channel logic."""
        # Guard: ensure indicators have sufficient data
        if len(self.donchian_high) == 0 or len(self.donchian_low) == 0:
            return

        if not self.position:  # Not in market
            # Buy when price hits upper channel
            if self.data.close[0] >= self.donchian_high[-1]:
                self.log_signal(
                    "DONCHIAN BUY",
                    price=self.data.close[0],
                    upper=self.donchian_high[-1]
                )
                self.enter_long()

        else:  # In market
            # Sell when price hits lower channel or middle line
            if self.data.close[0] <= self.donchian_low[-1]:
                self.log_signal(
                    "DONCHIAN SELL",
                    price=self.data.close[0],
                    lower=self.donchian_low[-1]
                )
                self.exit_position()


# Import ML strategy
from .ml_trend_strategy import MLTrendStrategy

# Strategy factory mapping
TREND_FOLLOWING_STRATEGIES = {
    'sma_cross': SMACrossStrategy,
    'breakout': BreakoutStrategy,
    'momentum': MomentumStrategy,
    'donchian': DonchianStrategy,
    'ml_trend': MLTrendStrategy,
}


def get_strategy_class(strategy_type: str):
    """Get strategy class by type."""
    return TREND_FOLLOWING_STRATEGIES.get(strategy_type)