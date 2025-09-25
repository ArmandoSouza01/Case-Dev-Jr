"""
Mean reversion strategies for Backtrader.
"""
import backtrader as bt
import numpy as np
from .base import BaseStrategy


class MeanReversionStrategy(BaseStrategy):
    """
    Mean Reversion Strategy using Bollinger Bands.

    Buys when price touches lower Bollinger Band.
    Sells when price touches upper Bollinger Band or SMA.
    """

    params = (
        ('period', 20),
        ('std_dev', 2.0),
        ('rsi_period', 14),
        ('rsi_oversold', 30),
        ('rsi_overbought', 70),
    )

    def __init__(self):
        super().__init__()

        # Bollinger Bands
        self.bollinger = bt.indicators.BollingerBands(
            self.data.close,
            period=self.params.period,
            devfactor=self.params.std_dev
        )

        # RSI for confirmation - add safety check
        # Backtrader's built-in RSI can divide by zero on perfectly trending data
        # so we provide a small, safe RSI implementation that adds an epsilon
        # to the denominator to avoid ZeroDivisionError during once-phase.
        class SafeRSI(bt.Indicator):
            lines = ('rsi',)
            params = (('period', 14),)

            def __init__(self):
                self.addminperiod(int(self.p.period) + 1)

            def next(self):
                period = int(self.p.period)
                # use the indicator's data close line
                data_close = getattr(self.data, 'close', self.data)
                if len(data_close) < period + 1:
                    self.lines.rsi[0] = 50.0
                    return

                # Gather closing prices for the window (oldest first)
                closes = [data_close[-i] for i in range(period, -1, -1)][1:]
                if len(closes) < 2:
                    self.lines.rsi[0] = 50.0
                    return

                deltas = np.diff(np.array(closes, dtype=float))
                gains = np.where(deltas > 0, deltas, 0.0)
                losses = np.where(deltas < 0, -deltas, 0.0)

                avg_gain = gains.mean() if gains.size > 0 else 0.0
                avg_loss = losses.mean() if losses.size > 0 else 0.0

                rs = avg_gain / (avg_loss + 1e-8)
                rsi_val = 100.0 - (100.0 / (1.0 + rs))
                self.lines.rsi[0] = float(rsi_val)

        # Pass the data feed (not the close line) to avoid LineSeriesStub attribute issues
        self.rsi = SafeRSI(self.data, period=self.params.rsi_period)
        
        # Add safety check for zero values
        self.price_safety = bt.indicators.Max(self.data.close, 0.01)

        # Simple moving average for exit
        self.sma = bt.indicators.SimpleMovingAverage(
            self.data.close, period=self.params.period
        )

        self.logger.info(
            "Mean reversion strategy initialized",
            period=self.params.period,
            std_dev=self.params.std_dev,
            rsi_period=self.params.rsi_period
        )

    def strategy_logic(self):
        """Mean reversion logic."""
        # Guard: ensure indicators have values
        if len(self.bollinger.lines.bot) == 0 or len(self.rsi) == 0 or len(self.sma) == 0:
            return

        if not self.position:  # Not in market
            # Buy when price is below lower BB and RSI is oversold
            if (self.data.close[0] <= self.bollinger.lines.bot[0] and
                self.rsi[0] < self.params.rsi_oversold):

                self.log_signal(
                    "MEAN_REVERSION BUY",
                    price=self.data.close[0],
                    lower_bb=self.bollinger.lines.bot[0],
                    rsi=self.rsi[0]
                )
                self.enter_long()

        else:  # In market
            # Exit when price hits SMA or upper BB, or RSI is overbought
            if (self.data.close[0] >= self.sma[0] or
                self.data.close[0] >= self.bollinger.lines.top[0] or
                self.rsi[0] > self.params.rsi_overbought):

                self.log_signal(
                    "MEAN_REVERSION SELL",
                    price=self.data.close[0],
                    sma=self.sma[0],
                    upper_bb=self.bollinger.lines.top[0],
                    rsi=self.rsi[0]
                )
                self.exit_position()