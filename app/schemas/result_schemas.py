"""
Schemas for backtest results, trades, positions, and metrics.
"""
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import Field, field_validator, ConfigDict
from pydantic.types import PositiveFloat, PositiveInt

from app.schemas.base import SchemaBase, IDMixin, DateTimeMixin, PaginatedResponse


class TradeSide(str, Enum):
    """
    Enumeration for trade sides.
    """
    BUY = "buy"
    SELL = "sell"


class TradeStatus(str, Enum):
    """
    Enumeration for trade status.
    """
    OPEN = "open"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class TradeSchema(IDMixin, DateTimeMixin):
    """
    Schema for individual trade results.
    """
    
    backtest_id: str = Field(..., description="Backtest UUID")
    date: datetime = Field(..., description="Trade execution date and time")
    side: TradeSide = Field(..., description="Trade side (buy/sell)")
    price: PositiveFloat = Field(..., description="Execution price per share")
    size: PositiveInt = Field(..., description="Trade size in shares")
    commission: float = Field(
        ...,
        ge=0.0,
        description="Commission paid for this trade"
    )
    pnl: Optional[float] = Field(
        None,
        description="Profit/Loss for closed trades (None for open trades)"
    )
    
    # Additional trade metadata
    signal: Optional[str] = Field(
        None,
        description="Strategy signal that triggered the trade",
        examples=["sma_cross_up", "breakout", "momentum_buy"]
    )
    
    entry_price: Optional[float] = Field(
        None,
        description="Entry price for position (for sell trades)"
    )
    
    holding_period: Optional[int] = Field(
        None,
        ge=0,
        description="Holding period in days (for closed trades)"
    )
    
    portfolio_value: Optional[float] = Field(
        None,
        description="Total portfolio value at trade execution"
    )
    
    @field_validator('pnl')
    @classmethod
    def validate_pnl(cls, v: Optional[float], info) -> Optional[float]:
        """Validate PnL logic."""
        # PnL should only be present for sell trades or closed positions
        if v is not None and info.data.get('side') == TradeSide.BUY:
            # For buy trades, PnL should typically be None unless it's a short cover
            pass
        return v
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "createdAt": "2024-01-15T10:30:00Z",
                    "updatedAt": "2024-01-15T10:30:00Z",
                    "backtestId": "987fcdeb-51a2-43d1-9f4e-123456789abc",
                    "date": "2024-01-15T10:30:00Z",
                    "side": "buy",
                    "price": 185.50,
                    "size": 100,
                    "commission": 1.00,
                    "pnl": None,
                    "signal": "sma_cross_up",
                    "portfolioValue": 98500.00
                }
            ]
        }
    )


class TradeListResponse(PaginatedResponse[TradeSchema]):
    """
    Schema for paginated trade list response.
    """
    pass


class DailyPositionSchema(IDMixin, DateTimeMixin):
    """
    Schema for daily position data.
    """
    
    backtest_id: str = Field(..., description="Backtest UUID")
    date: datetime = Field(..., description="Position date")
    position_size: int = Field(
        ...,
        description="Position size in shares (positive for long, negative for short)"
    )
    cash: float = Field(
        ...,
        ge=0.0,
        description="Available cash in the portfolio"
    )
    equity: PositiveFloat = Field(
        ...,
        description="Total portfolio equity (cash + position value)"
    )
    drawdown: Optional[float] = Field(
        None,
        le=0.0,
        description="Current drawdown as negative percentage (-0.05 = -5%)"
    )
    
    # Additional position metrics
    position_value: Optional[float] = Field(
        None,
        description="Market value of current position"
    )
    
    unrealized_pnl: Optional[float] = Field(
        None,
        description="Unrealized profit/loss of current position"
    )
    
    realized_pnl: Optional[float] = Field(
        None,
        description="Realized profit/loss for the day"
    )
    
    portfolio_weight: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Position weight in portfolio (0.0 to 1.0)"
    )
    
    benchmark_value: Optional[float] = Field(
        None,
        description="Buy-and-hold benchmark value for comparison"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "createdAt": "2024-01-15T00:00:00Z",
                    "updatedAt": "2024-01-15T00:00:00Z",
                    "backtestId": "987fcdeb-51a2-43d1-9f4e-123456789abc",
                    "date": "2024-01-15",
                    "positionSize": 100,
                    "cash": 81450.00,
                    "equity": 100000.00,
                    "drawdown": -0.025,
                    "positionValue": 18550.00,
                    "unrealizedPnl": 50.00,
                    "portfolioWeight": 0.1855
                }
            ]
        }
    )


class DailyPositionListResponse(PaginatedResponse[DailyPositionSchema]):
    """
    Schema for paginated daily position list response.
    """
    pass


class MetricsSchema(IDMixin, DateTimeMixin):
    """
    Schema for backtest performance metrics.
    """
    
    backtest_id: str = Field(..., description="Backtest UUID")
    
    # Core performance metrics
    total_return: float = Field(
        ...,
        description="Total return as percentage (0.15 = 15%)"
    )
    
    annualized_return: Optional[float] = Field(
        None,
        description="Annualized return as percentage"
    )
    
    sharpe_ratio: float = Field(
        ...,
        description="Sharpe ratio (risk-adjusted return)"
    )
    
    max_drawdown: float = Field(
        ...,
        le=0.0,
        description="Maximum drawdown as negative percentage (-0.15 = -15%)"
    )
    
    win_rate: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Win rate as decimal (0.65 = 65%)"
    )
    
    avg_trade_return: float = Field(
        ...,
        description="Average trade return as percentage"
    )
    
    # Trade statistics
    total_trades: PositiveInt = Field(..., description="Total number of trades")
    winning_trades: int = Field(
        ...,
        ge=0,
        description="Number of winning trades"
    )
    losing_trades: int = Field(
        ...,
        ge=0,
        description="Number of losing trades"
    )
    
    # Additional risk metrics
    volatility: Optional[float] = Field(
        None,
        ge=0.0,
        description="Portfolio volatility (annualized standard deviation)"
    )
    
    sortino_ratio: Optional[float] = Field(
        None,
        description="Sortino ratio (downside risk-adjusted return)"
    )
    
    calmar_ratio: Optional[float] = Field(
        None,
        description="Calmar ratio (return/max drawdown)"
    )
    
    # Drawdown metrics
    max_drawdown_duration: Optional[int] = Field(
        None,
        ge=0,
        description="Maximum drawdown duration in days"
    )
    
    avg_drawdown_duration: Optional[float] = Field(
        None,
        ge=0.0,
        description="Average drawdown duration in days"
    )
    
    # Trade analysis
    avg_winning_trade: Optional[float] = Field(
        None,
        description="Average winning trade return"
    )
    
    avg_losing_trade: Optional[float] = Field(
        None,
        description="Average losing trade return"
    )
    
    largest_winning_trade: Optional[float] = Field(
        None,
        description="Largest winning trade return"
    )
    
    largest_losing_trade: Optional[float] = Field(
        None,
        description="Largest losing trade return"
    )
    
    profit_factor: Optional[float] = Field(
        None,
        ge=0.0,
        description="Profit factor (gross profit / gross loss)"
    )
    
    # Consecutive trade metrics
    max_consecutive_wins: Optional[int] = Field(
        None,
        ge=0,
        description="Maximum consecutive winning trades"
    )
    
    max_consecutive_losses: Optional[int] = Field(
        None,
        ge=0,
        description="Maximum consecutive losing trades"
    )
    
    # Benchmark comparison
    benchmark_return: Optional[float] = Field(
        None,
        description="Buy-and-hold benchmark return"
    )
    
    alpha: Optional[float] = Field(
        None,
        description="Alpha (excess return over benchmark)"
    )
    
    beta: Optional[float] = Field(
        None,
        description="Beta (correlation with benchmark)"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "createdAt": "2024-01-15T10:30:00Z",
                    "updatedAt": "2024-01-15T10:30:00Z",
                    "backtestId": "987fcdeb-51a2-43d1-9f4e-123456789abc",
                    "totalReturn": 0.155,
                    "annualizedReturn": 0.142,
                    "sharpeRatio": 1.25,
                    "maxDrawdown": -0.083,
                    "winRate": 0.65,
                    "avgTradeReturn": 0.021,
                    "totalTrades": 45,
                    "winningTrades": 29,
                    "losingTrades": 16,
                    "volatility": 0.18,
                    "sortinoRatio": 1.85,
                    "calmarRatio": 1.71,
                    "profitFactor": 1.8,
                    "maxConsecutiveWins": 7,
                    "maxConsecutiveLosses": 4
                }
            ]
        }
    )


class EquityCurvePoint(SchemaBase):
    """
    Schema for equity curve data points.
    """
    
    date: datetime = Field(..., description="Date")
    equity: PositiveFloat = Field(..., description="Portfolio equity value")
    drawdown: float = Field(
        ...,
        le=0.0,
        description="Drawdown percentage (negative value)"
    )
    benchmark: Optional[float] = Field(
        None,
        description="Benchmark value (buy & hold) for comparison"
    )
    cash: Optional[float] = Field(None, description="Cash component")
    position_value: Optional[float] = Field(None, description="Position value component")
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "date": "2024-01-15",
                    "equity": 102500.00,
                    "drawdown": -0.025,
                    "benchmark": 101200.00,
                    "cash": 85000.00,
                    "positionValue": 17500.00
                }
            ]
        }
    )


class BacktestResultsSummary(SchemaBase):
    """
    Schema for comprehensive backtest results summary.
    """
    
    backtest_id: str = Field(..., description="Backtest UUID")
    ticker: str = Field(..., description="Stock ticker")
    strategy_type: str = Field(..., description="Strategy type")
    period: Dict[str, date] = Field(..., description="Backtest period")
    
    # Key metrics
    metrics: MetricsSchema = Field(..., description="Performance metrics")
    
    # Summary statistics
    trade_count: int = Field(..., description="Total number of trades")
    position_count: int = Field(..., description="Total number of positions")
    equity_curve_points: int = Field(..., description="Number of equity curve points")
    
    # Performance summary
    best_trade: Optional[float] = Field(None, description="Best single trade return")
    worst_trade: Optional[float] = Field(None, description="Worst single trade return")
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "backtestId": "987fcdeb-51a2-43d1-9f4e-123456789abc",
                    "ticker": "AAPL",
                    "strategyType": "trend_following",
                    "period": {
                        "start": "2023-01-01",
                        "end": "2023-12-31"
                    },
                    "tradeCount": 45,
                    "positionCount": 23,
                    "equityCurvePoints": 252,
                    "bestTrade": 0.085,
                    "worstTrade": -0.045
                }
            ]
        }
    )
