"""
Base strategy classes and risk management for Backtrader.
"""
import backtrader as bt
import pandas as pd
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
from abc import abstractmethod

from app.utils.logging import get_logger


class RiskManagement:
    """Risk management utilities for position sizing and stop losses."""

    @staticmethod
    def calculate_position_size(
        capital: float,
        entry_price: float,
        stop_price: float,
        risk_percent: float = 0.01
    ) -> int:
        """
        Calculate position size based on 1% risk rule.

        Args:
            capital: Available capital
            entry_price: Entry price
            stop_price: Stop loss price
            risk_percent: Risk percentage (default 1%)

        Returns:
            Position size in shares
        """
        if stop_price <= 0 or entry_price <= 0:
            return 0

        risk_amount = capital * risk_percent
        price_diff = abs(entry_price - stop_price)

        if price_diff == 0:
            return 0

        position_size = int(risk_amount / price_diff)

        # Ensure we don't exceed available capital
        max_size = int(capital / entry_price)
        return min(position_size, max_size)

    @staticmethod
    def calculate_atr_stop(prices: pd.DataFrame, period: int = 14, multiplier: float = 2.0) -> float:
        """Calculate ATR-based stop loss."""
        if len(prices) < period:
            return 0.0

        high_low = prices['high'] - prices['low']
        high_close = abs(prices['high'] - prices['close'].shift())
        low_close = abs(prices['low'] - prices['close'].shift())

        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = true_range.rolling(window=period).mean().iloc[-1]

        return atr * multiplier


class StrategyMixin:
    """Mixin class with common strategy utilities."""

    def log_trade(self, action: str, price: float, size: int = None):
        """Log trade execution."""
        size = size or self.position.size
        cash = self.broker.get_cash()
        value = self.broker.get_value()

        self.logger.info(
            f"{action} {self.data._name} at {price:.2f}",
            size=size, cash=cash, value=value
        )

    def log_signal(self, signal: str, **kwargs):
        """Log trading signal."""
        self.logger.info(f"Signal: {signal}", **kwargs)
    
    def log_info(self, message: str, **kwargs):
        """Log info message."""
        self.logger.info(message, **kwargs)
    
    def log_error(self, message: str, **kwargs):
        """Log error message."""
        self.logger.error(message, **kwargs)

    def get_indicator_value(self, indicator, index: int = 0):
        """Safely get indicator value."""
        try:
            return indicator[index] if len(indicator) > abs(index) else None
        except (IndexError, TypeError):
            return None


class BaseStrategy(bt.Strategy, StrategyMixin):
    """
    Base strategy class with risk management and logging.

    All trading strategies should inherit from this class.
    """

    params = (
        ('initial_cash', 100000),
        ('commission', 0.001),
        ('risk_percent', 0.01),  # 1% risk per trade
        ('atr_period', 14),
        ('atr_multiplier', 2.0),
        ('min_periods', 50),  # Minimum periods before trading
    )

    def __init__(self):
        super().__init__()
        self.logger = get_logger(self.__class__.__name__)

        # Initialize tracking variables
        self.order = None
        self.entry_price = None
        self.stop_price = None
        self.trade_count = 0
        self.winning_trades = 0
        self.losing_trades = 0

        # Initialize indicators that all strategies need lazily to avoid
        # backtrader "once" phase errors when the data series is shorter
        # than indicator periods. Instantiate on-demand in calculate_stop_loss.
        self.atr = None

        # Risk manager object
        self.risk_manager = type('RiskManager', (), {
            'max_position_size': 0.1,  # 10% max position size
            'risk_percent': self.params.risk_percent,
            'atr_period': self.params.atr_period,
            'atr_multiplier': self.params.atr_multiplier
        })()

        self.logger.info(
            "Strategy initialized",
            initial_cash=self.params.initial_cash,
            commission=self.params.commission,
            risk_percent=self.params.risk_percent
        )

    def start(self):
        """Called when the strategy starts."""
        self.logger.info("Strategy started")

    def stop(self):
        """Called when the strategy stops."""
        # Close any open positions
        if self.position.size > 0:
            self.logger.info(f"Closing long position of {self.position.size} shares")
            self.exit_long()
        elif self.position.size < 0:
            self.logger.info(f"Closing short position of {self.position.size} shares")
            self.exit_short()
            
        win_rate = self.winning_trades / max(self.trade_count, 1) * 100
        self.logger.info(
            "Strategy stopped",
            total_trades=self.trade_count,
            winning_trades=self.winning_trades,
            losing_trades=self.losing_trades,
            win_rate=f"{win_rate:.1f}%",
            final_value=self.broker.get_value()
        )

    def next(self):
        """Main strategy logic - called for each bar."""
        # Don't trade in the first few periods
        if len(self.data) < self.params.min_periods:
            return

        # Check for pending orders
        if self.order:
            return

        # Call the strategy-specific logic
        self.strategy_logic()

    @abstractmethod
    def strategy_logic(self):
        """Strategy-specific logic to be implemented by subclasses."""
        pass

    def buy_signal(self) -> bool:
        """Check if buy conditions are met."""
        return False

    def sell_signal(self) -> bool:
        """Check if sell conditions are met."""
        return False

    def calculate_position_size(self) -> int:
        """Calculate position size with 1% risk rule."""
        # Calculate stop loss first if not set
        if not self.stop_price:
            self.stop_price = self.calculate_stop_loss()
        
        # If still no stop price, use conservative sizing
        if not self.stop_price or self.stop_price <= 0:
            return int(self.broker.get_cash() * 0.01 / self.data.close[0])

        return RiskManagement.calculate_position_size(
            capital=self.broker.get_cash(),
            entry_price=self.data.close[0],
            stop_price=self.stop_price,
            risk_percent=self.params.risk_percent
        )

    def calculate_stop_loss(self) -> float:
        """Calculate stop loss price."""
        # Lazily create ATR if enough data exists
        if self.atr is None:
            try:
                if len(self.data) < int(self.params.atr_period):
                    return 0.0
                self.atr = bt.indicators.AverageTrueRange(self.data, period=self.params.atr_period)
            except Exception:
                return 0.0

        # If ATR still has no values, return conservative stop
        try:
            atr_value = self.atr[0]
        except Exception:
            return 0.0
        if self.position.size > 0:  # Long position
            return self.data.close[0] - (atr_value * self.params.atr_multiplier)
        elif self.position.size < 0:  # Short position
            return self.data.close[0] + (atr_value * self.params.atr_multiplier)

        return 0.0

    def enter_long(self):
        """Enter long position with 1% risk management."""
        if self.position.size == 0:
            # Calculate stop loss and position size
            self.stop_price = self.calculate_stop_loss()
            size = self.calculate_position_size()

            if size > 0:
                self.order = self.buy(size=size)
                self.entry_price = self.data.close[0]
                
                # Log with risk details
                risk_amount = self.broker.get_cash() * self.params.risk_percent
                self.logger.info(
                    f"LONG ENTRY: {size} shares at {self.data.close[0]:.2f}",
                    stop_loss=f"{self.stop_price:.2f}",
                    risk_amount=f"{risk_amount:.2f}",
                    risk_percent=f"{self.params.risk_percent*100:.1f}%"
                )

    def enter_short(self):
        """Enter short position with 1% risk management."""
        if self.position.size == 0:
            # Calculate stop loss and position size  
            self.stop_price = self.calculate_stop_loss()
            size = self.calculate_position_size()

            if size > 0:
                self.order = self.sell(size=size)
                self.entry_price = self.data.close[0]
                
                # Log with risk details
                risk_amount = self.broker.get_cash() * self.params.risk_percent
                self.logger.info(
                    f"SHORT ENTRY: {size} shares at {self.data.close[0]:.2f}",
                    stop_loss=f"{self.stop_price:.2f}",
                    risk_amount=f"{risk_amount:.2f}",
                    risk_percent=f"{self.params.risk_percent*100:.1f}%"
                )

    def exit_position(self):
        """Exit current position."""
        if self.position.size != 0:
            self.order = self.close()
            self.log_trade("CLOSE", self.data.close[0])

    # Backwards-compat convenience methods expected by older code/tests
    def exit_long(self):
        """Compatibility wrapper for closing long positions."""
        self.exit_position()

    def exit_short(self):
        """Compatibility wrapper for closing short positions."""
        self.exit_position()

    def notify_order(self, order):
        """Called when order status changes."""
        if order.status in [order.Submitted, order.Accepted]:
            return

        if order.status in [order.Completed]:
            if order.isbuy():
                self.log_trade(
                    "BUY EXECUTED",
                    order.executed.price,
                    order.executed.size
                )
            elif order.issell():
                self.log_trade(
                    "SELL EXECUTED",
                    order.executed.price,
                    order.executed.size
                )

        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.logger.warning(f"Order {order.status}")

        self.order = None

    def notify_trade(self, trade):
        """Called when a trade is closed."""
        if not trade.isclosed:
            return

        self.trade_count += 1
        pnl = trade.pnl

        if pnl > 0:
            self.winning_trades += 1
        else:
            self.losing_trades += 1

        # Guard against division by zero in percentage calculation
        trade_value = getattr(trade, 'value', 0) or 0
        pnl_percent_str = "0.00%"
        if trade_value:
            try:
                pnl_percent_str = f"{(getattr(trade, 'pnlcomm', pnl) / trade_value) * 100:.2f}%"
            except Exception:
                pnl_percent_str = "0.00%"

        self.logger.info(
            "Trade closed",
            pnl=f"{pnl:.2f}",
            pnl_percent=pnl_percent_str
        )


class SimpleTestStrategy(BaseStrategy):
    """Simple test strategy for verification."""

    def strategy_logic(self):
        """Simple buy and hold for testing."""
        if not self.position and len(self.data) == self.params.min_periods:
            self.enter_long()
        elif self.position.size > 0 and len(self.data) >= self.params.min_periods + 1:  # Sell after entry
            self.exit_long()