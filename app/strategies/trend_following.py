"""
Trend following strategies for Backtrader.
"""
import backtrader as bt
import numpy as np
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

        # Create moving averages lazily (compute in strategy_logic to avoid once-phase issues)
        self.fast_period = int(fast_period)
        self.slow_period = int(slow_period)
        self.fast_sma = None
        self.slow_sma = None
        self.crossover = None

        self.logger.info(
            "SMA Cross strategy initialized",
            fast_period=fast_period,
            slow_period=slow_period
        )

    def strategy_logic(self):
        """SMA crossover logic."""
        # Ensure enough history to compute SMAs
        if len(self.data) < max(self.fast_period, self.slow_period):
            return

        # Compute SMAs manually for robustness
        def recent_mean(period):
            vals = [float(self.data.close[-i]) for i in range(0, period)]
            return sum(vals) / len(vals) if len(vals) > 0 else 0.0

        sma_fast = recent_mean(self.fast_period)
        sma_slow = recent_mean(self.slow_period)

        # crossover: positive when fast > slow, negative when fast < slow
        crossover_val = 1 if sma_fast > sma_slow else (-1 if sma_fast < sma_slow else 0)

        if not self.position:  # Not in market
            if crossover_val > 0:
                self.log_signal("BUY", fast_sma=sma_fast, slow_sma=sma_slow)
                self.enter_long()
        else:
            if crossover_val < 0:
                self.log_signal("SELL", fast_sma=sma_fast, slow_sma=sma_slow)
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

        # Use manual computation for highest/lowest to avoid once-phase issues
        self.entry_period = int(entry_period)
        self.exit_period = int(self.params.exit_period)
        self.highest = None
        self.lowest = None
        self.initial_high = None
        self.initial_low = None

        # Ensure the base strategy's min_periods does not block our logic
        try:
            self.params.min_periods = max(1, self.entry_period + 1)
        except Exception:
            # If params not writable for some reason, ignore
            pass

        self.logger.info(
            "Breakout strategy initialized",
            entry_period=entry_period,
            exit_period=self.params.exit_period
        )

    def strategy_logic(self):
        """Breakout logic."""
        # Ensure enough history to compute channels
        if len(self.data) < max(self.entry_period, self.exit_period) + 1:
            return

        # Compute previous highest and lowest (exclude current bar)
        def prev_high(period):
            vals = [float(self.data.high[-i]) for i in range(1, period + 1)]
            return max(vals) if vals else None

        def prev_low(period):
            vals = [float(self.data.low[-i]) for i in range(1, period + 1)]
            return min(vals) if vals else None

        highest_prev = prev_high(self.entry_period)
        lowest_prev = prev_low(self.exit_period)

        if highest_prev is None or lowest_prev is None:
            return

        # Capture the initial static channel (first time we have enough history)
        if self.initial_high is None and len(self.data) >= self.entry_period + 1:
            try:
                self.initial_high = highest_prev
                self.initial_low = lowest_prev
                self.logger.info("Initial breakout channel set", initial_high=self.initial_high, initial_low=self.initial_low)
            except Exception:
                pass

        price = float(self.data.close[0])

        # Log the check for easier debugging (first few checks and then periodic)
        if not hasattr(self, '_breakout_debug_count'):
            self._breakout_debug_count = 0
        do_log = False
        if self._breakout_debug_count < 5:
            do_log = True
        elif len(self.data) >= self.entry_period and len(self.data) % 3 == 0:
            do_log = True

        if do_log:
            # Use info so tests capture the output
            self.logger.info(
                "Breakout check",
                bar=len(self.data), price=price, highest_prev=highest_prev, lowest_prev=lowest_prev
            )
            self._breakout_debug_count += 1

        if not self.position:
            # Prefer the initial static channel for breakout detection if available
            threshold = self.initial_high if self.initial_high is not None else highest_prev
            if price >= threshold:
                self.log_signal("BREAKOUT BUY", price=price, highest=threshold)
                self.enter_long()
        else:
            if price <= lowest_prev:
                self.log_signal("BREAKDOWN SELL", price=price, lowest=lowest_prev)
                self.exit_position()

    def next(self):
        """Run breakout logic each bar regardless of BaseStrategy.min_periods.

        The strategy_logic has its own history checks so this is safe and
        ensures breakout checks run when needed even if the global min_periods
        is high.
        """
        # Respect pending orders
        if getattr(self, 'order', None):
            return

        # Log that next is running (first few bars)
        if not hasattr(self, '_next_debug_count'):
            self._next_debug_count = 0
        if self._next_debug_count < 5:
            self.logger.info("Breakout next", bar=len(self.data))
            self._next_debug_count += 1

        try:
            self.strategy_logic()
        except Exception as e:
            # Log and ignore to avoid stopping the backtest
            self.logger.exception("Error in BreakoutStrategy.next", error=str(e))

    def stop(self):
        """Log additional diagnostic info at stop."""
        try:
            bars = len(self.data)
        except Exception:
            bars = None
        self.logger.info("Breakout stop diagnostic", bars=bars)
        # Call base class stop to keep usual behavior
        try:
            super().stop()
        except Exception:
            pass

    def enter_long(self):
        """Log sizing and stop info before entering long for debugging."""
        try:
            # Compute stop and size without placing order
            stop = self.calculate_stop_loss()
            size = self.calculate_position_size()
        except Exception as e:
            stop = None
            size = None
            self.logger.exception("Error computing size/stop", error=str(e))

        self.logger.info("Breakout enter_long check", price=float(self.data.close[0]), stop=stop, size=size)

        # If size seems valid, delegate to base implementation
        try:
            super().enter_long()
        except Exception as e:
            self.logger.exception("Error executing enter_long", error=str(e))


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


        # We'll compute momentum and RSI manually to avoid backtrader once-phase issues
        self.lookback_period = int(lookback_period)
        self.rsi_period = int(self.params.rsi_period)
        self.entry_bar = None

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
            # Compute momentum safely
            if len(self.data) > self.lookback_period:
                try:
                    prev_price = float(self.data.close[-self.lookback_period])
                    curr_price = float(self.data.close[0])
                    momentum_val = (curr_price / prev_price - 1) if prev_price != 0 else 0.0
                except Exception:
                    momentum_val = 0.0

                # Compute RSI manually
                rsi_val = 50.0
                if len(self.data) >= self.rsi_period + 1:
                    closes = [float(self.data.close[-i]) for i in range(self.rsi_period, -1, -1)][:-1]
                    if len(closes) >= 2:
                        deltas = np.diff(np.array(closes))
                        gains = np.where(deltas > 0, deltas, 0.0)
                        losses = np.where(deltas < 0, -deltas, 0.0)
                        avg_gain = gains.mean() if gains.size > 0 else 0.0
                        avg_loss = losses.mean() if losses.size > 0 else 0.0
                        rs = avg_gain / (avg_loss + 1e-8)
                        rsi_val = 100.0 - (100.0 / (1.0 + rs))

                if (momentum_val > self.params.momentum_threshold and rsi_val < self.params.rsi_overbought):
                    self.log_signal("MOMENTUM BUY", momentum=momentum_val, rsi=rsi_val)
                    self.enter_long()
                    self.entry_bar = len(self.data)

        else:  # In market
            # Exit conditions
            bars_held = len(self.data) - self.entry_bar if self.entry_bar else 0

            # Exit if momentum turns negative or holding period exceeded
            momentum_val = 0.0
            if len(self.data) > self.lookback_period:
                try:
                    prev_price = float(self.data.close[-self.lookback_period])
                    curr_price = float(self.data.close[0])
                    momentum_val = (curr_price / prev_price - 1) if prev_price != 0 else 0.0
                except Exception:
                    momentum_val = 0.0

            if (momentum_val < -self.params.momentum_threshold or bars_held >= self.params.holding_period):
                self.log_signal("MOMENTUM SELL", momentum=momentum_val, bars_held=bars_held)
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