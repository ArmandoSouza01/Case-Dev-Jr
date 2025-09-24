"""
Simplified backtest models following the original case schema.
"""
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Numeric, Integer, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import enum

from app.models.base import BaseModel


class BacktestStatus(str, enum.Enum):
    """Enumeration for backtest status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class StrategyType(str, enum.Enum):
    """Enumeration for strategy types."""
    TREND_FOLLOWING = "trend_following"
    MEAN_REVERSION = "mean_reversion"
    ML_STRATEGY = "ml_strategy"
    DONCHIAN_BREAKOUT = "donchian_breakout"
    MOMENTUM = "momentum"
    SMA_CROSS = "sma_cross"


class Backtest(BaseModel):
    """
    Model for backtest configurations and results - simplified schema.
    backtests(id, created_at, ticker, start_date, end_date, strategy_type, strategy_params_json, initial_cash, commission, status)
    """

    __tablename__ = "backtests"

    ticker = Column(String(20), nullable=False, index=True, comment="Symbol ticker")
    start_date = Column(DateTime(timezone=True), nullable=False, comment="Backtest start date")
    end_date = Column(DateTime(timezone=True), nullable=False, comment="Backtest end date")
    strategy_type = Column(String(50), nullable=False, comment="Strategy type")
    strategy_params_json = Column(JSONB, nullable=True, comment="Strategy parameters as JSON")
    initial_cash = Column(Numeric(precision=12, scale=2), nullable=False, default=100000, comment="Initial capital")
    commission = Column(Numeric(precision=6, scale=4), nullable=False, default=0.001, comment="Commission rate")
    status = Column(String(20), nullable=False, default="pending", comment="Backtest status")
    # error_message = Column(Text, nullable=True, comment="Error message if backtest failed")  # Will be added by migration

    # Relationships
    trades = relationship("Trade", back_populates="backtest", cascade="all, delete-orphan")
    daily_positions = relationship("DailyPosition", back_populates="backtest", cascade="all, delete-orphan")
    metrics = relationship("Metric", back_populates="backtest", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        status_val = self.status.value if hasattr(self.status, 'value') else self.status
        return f"<Backtest(ticker={self.ticker}, status={status_val})>"


class Trade(BaseModel):
    """
    Model for individual trades - simplified schema.
    trades(id, backtest_id, date, side, price, size, commission, pnl)
    """

    __tablename__ = "trades"

    backtest_id = Column(
        UUID(as_uuid=True),
        ForeignKey("backtests.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    date = Column(DateTime(timezone=True), nullable=False, comment="Trade date")
    side = Column(String(10), nullable=False, comment="Trade side (buy/sell)")
    price = Column(Numeric(precision=12, scale=4), nullable=False, comment="Trade price")
    size = Column(Integer, nullable=False, comment="Trade size (shares)")
    commission = Column(Numeric(precision=8, scale=4), nullable=False, default=0, comment="Commission paid")
    pnl = Column(Numeric(precision=12, scale=4), nullable=True, comment="Profit/Loss")

    # Relationships
    backtest = relationship("Backtest", back_populates="trades")

    def __repr__(self) -> str:
        return f"<Trade(backtest_id={self.backtest_id}, side={self.side}, price={self.price})>"


class DailyPosition(BaseModel):
    """
    Model for daily portfolio positions - simplified schema.
    daily_positions(id, backtest_id, date, position_size, cash, equity, drawdown)
    """

    __tablename__ = "daily_positions"

    backtest_id = Column(
        UUID(as_uuid=True),
        ForeignKey("backtests.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    date = Column(DateTime(timezone=True), nullable=False, comment="Position date")
    position_size = Column(Integer, nullable=False, default=0, comment="Position size (shares)")
    cash = Column(Numeric(precision=12, scale=2), nullable=False, comment="Available cash")
    equity = Column(Numeric(precision=12, scale=2), nullable=False, comment="Total equity")
    drawdown = Column(Numeric(precision=8, scale=4), nullable=True, comment="Current drawdown")

    # Relationships
    backtest = relationship("Backtest", back_populates="daily_positions")

    def __repr__(self) -> str:
        return f"<DailyPosition(backtest_id={self.backtest_id}, date={self.date})>"


class Metric(BaseModel):
    """
    Model for backtest performance metrics - simplified schema.
    metrics(id, backtest_id, total_return, sharpe, max_drawdown, win_rate, avg_trade_return)
    """

    __tablename__ = "metrics"

    backtest_id = Column(
        UUID(as_uuid=True),
        ForeignKey("backtests.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    total_return = Column(Numeric(precision=8, scale=4), nullable=True, comment="Total return")
    sharpe = Column(Numeric(precision=8, scale=4), nullable=True, comment="Sharpe ratio")
    max_drawdown = Column(Numeric(precision=8, scale=4), nullable=True, comment="Maximum drawdown")
    win_rate = Column(Numeric(precision=8, scale=4), nullable=True, comment="Win rate")
    avg_trade_return = Column(Numeric(precision=8, scale=4), nullable=True, comment="Average trade return")
    total_trades = Column(Integer, nullable=True, default=0, comment="Total number of trades")
    winning_trades = Column(Integer, nullable=True, default=0, comment="Number of winning trades")
    losing_trades = Column(Integer, nullable=True, default=0, comment="Number of losing trades")

    # Relationships
    backtest = relationship("Backtest", back_populates="metrics")

    def __repr__(self) -> str:
        return f"<Metric(backtest_id={self.backtest_id}, total_return={self.total_return})>"
