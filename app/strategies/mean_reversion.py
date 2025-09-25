"""
Mean reversion strategies for Backtrader.
"""
import backtrader as bt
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
        self.rsi = bt.indicators.RelativeStrengthIndex(
            self.data.close, period=self.params.rsi_period
        )
        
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