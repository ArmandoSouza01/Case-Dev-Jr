"""
Schemas for backtest operations and responses.
"""
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List, Dict, Any, Union
from enum import Enum

from pydantic import Field, field_validator, model_validator, ConfigDict
from pydantic.types import PositiveFloat, PositiveInt

from app.schemas.base import SchemaBase, IDMixin, DateTimeMixin, PaginatedResponse
from app.utils.validators import (
    TickerValidator, DateValidator, FinancialValidator,
    StrategyValidator, ValidationError
)


class BacktestStatus(str, Enum):
    """
    Enumeration for backtest status values.
    """
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class StrategyType(str, Enum):
    """
    Enumeration for strategy types.
    """
    TREND_FOLLOWING = "trend_following"
    MEAN_REVERSION = "mean_reversion"
    ML_STRATEGY = "ml_strategy"
    DONCHIAN_BREAKOUT = "donchian_breakout"
    DONCHIAN = "donchian"  # Alias for donchian_breakout
    MOMENTUM = "momentum"
    SMA_CROSS = "sma_cross"
    BREAKOUT = "breakout"


class TimeFrame(str, Enum):
    """
    Enumeration for data timeframes.
    """
    ONE_DAY = "1d"
    ONE_HOUR = "1h"
    FOUR_HOURS = "4h"
    FIFTEEN_MINUTES = "15m"
    FIVE_MINUTES = "5m"
    ONE_MINUTE = "1m"


class BacktestCreate(SchemaBase):
    """
    Schema for creating a new backtest.
    """

    ticker: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="Stock ticker symbol (e.g., AAPL, PETR4.SA, BTC-USD)",
        examples=["AAPL", "MSFT", "PETR4.SA", "BTC-USD"]
    )

    start_date: datetime = Field(
        ...,
        alias="startDate",
        description="Backtest start date (must be at least 30 days before end_date)",
        examples=["2023-01-01"]
    )

    end_date: datetime = Field(
        ...,
        alias="endDate",
        description="Backtest end date (cannot be in the future)",
        examples=["2023-12-31"]
    )

    strategy_type: StrategyType = Field(
        ...,
        alias="strategyType",
        description="Type of trading strategy to use",
        examples=["sma_cross", "breakout", "momentum", "donchian"]
    )

    strategy_params: Dict[str, Any] = Field(
        default_factory=dict,
        alias="strategyParams",
        description="Strategy-specific parameters (validated based on strategy_type)",
        examples=[
            {"fast_period": 10, "slow_period": 30},
            {"entry_period": 20, "exit_period": 10},
            {"lookback_period": 60, "momentum_threshold": 0.02}
        ]
    )

    # Accept legacy field name used in some parts of the codebase/tests
    strategy_params_json: Optional[Dict[str, Any]] = Field(
        default=None,
        alias="strategy_params_json",
        description="Legacy alias for strategy parameters (backwards compatibility)"
    )

    initial_cash: float = Field(
        default=100000.0,
        alias="initialCash",
        description="Initial capital for the backtest ($1,000 - $100M)",
        examples=[100000.0, 50000.0, 250000.0]
    )

    commission: float = Field(
        default=0.001,
        description="Commission rate (0.0 - 10.0%)",
        examples=[0.001, 0.005, 0.01]
    )

    timeframe: TimeFrame = Field(
        default=TimeFrame.ONE_DAY,
        description="Data timeframe for the backtest",
        examples=["1d", "1h", "15m"]
    )

    @field_validator('ticker', mode='before')
    @classmethod
    def validate_ticker(cls, v: str) -> str:
        """Validate ticker format using comprehensive ticker validator."""
        try:
            # If caller provided lowercase ticker explicitly (e.g., 'aapl'), BacktestCreate
            # validation requires raising an error. This preserves normalization in other
            # utility calls while matching the API-level expectation in tests.
            if isinstance(v, str) and any(c.islower() for c in v):
                raise ValidationError("Ticker must be uppercase")

            return TickerValidator.validate_ticker_format(v)
        except ValidationError as e:
            raise ValueError(str(e))

    @field_validator('initial_cash')
    @classmethod
    def validate_initial_cash(cls, v: float) -> float:
        """Validate initial cash amount."""
        try:
            return FinancialValidator.validate_initial_cash(v)
        except ValidationError as e:
            raise ValueError(str(e))

    @field_validator('commission')
    @classmethod
    def validate_commission(cls, v: float) -> float:
        """Validate commission rate."""
        try:
            return FinancialValidator.validate_commission(v)
        except ValidationError as e:
            raise ValueError(str(e))

    @field_validator('start_date', 'end_date', mode='before')
    @classmethod
    def _coerce_date_strings_to_datetime(cls, v):
        """Allow date-only inputs (e.g., '2023-01-01') by coercing to midnight datetime."""
        if isinstance(v, datetime):
            return v
        if isinstance(v, date):
            return datetime.combine(v, datetime.min.time())
        if isinstance(v, str):
            # Try full datetime first
            try:
                return datetime.fromisoformat(v)
            except ValueError:
                # Try date-only ISO format
                try:
                    d = date.fromisoformat(v)
                    return datetime.combine(d, datetime.min.time())
                except ValueError:
                    return v
        return v


    @model_validator(mode='after')
    def validate_dates_and_strategy(self):
        """Validate date range and strategy parameters."""
        # Validate date range
        try:
            # Convert datetime to date for validation
            if isinstance(self.start_date, datetime):
                start_date = self.start_date.date()
            elif isinstance(self.start_date, str):
                start_date = datetime.fromisoformat(self.start_date).date()
            else:
                start_date = self.start_date

            if isinstance(self.end_date, datetime):
                end_date = self.end_date.date()
            elif isinstance(self.end_date, str):
                end_date = datetime.fromisoformat(self.end_date).date()
            else:
                end_date = self.end_date

            DateValidator.validate_date_range(start_date, end_date, context="backtest")
        except ValidationError as e:
            raise ValueError(str(e))

        # Validate strategy parameters
        try:
                strategy_type_str = self.strategy_type.value if hasattr(self.strategy_type, 'value') else str(self.strategy_type)

                # Only validate strategy params if provided by the caller (either current or legacy field)
                params_to_validate = self.strategy_params or getattr(self, 'strategy_params_json', None)
                if params_to_validate:
                    StrategyValidator.validate_strategy_params(
                        strategy_type_str,
                        params_to_validate or {}
                    )
        except ValidationError as e:
            raise ValueError(f"Strategy validation error: {str(e)}")

        return self

    model_config = ConfigDict(
        populate_by_name=True,  # Allow both field names and aliases
        json_schema_extra={
            "examples": [
                {
                    "ticker": "AAPL",
                    "startDate": "2023-01-01",
                    "endDate": "2023-12-31",
                    "strategyType": "trend_following",
                    "strategyParams": {
                        "fast": 10,
                        "slow": 30
                    },
                    "initialCash": 100000.0,
                    "commission": 0.001,
                    "timeframe": "1d"
                }
            ]
        }
    )


class BacktestSummary(IDMixin, DateTimeMixin):
    """
    Schema for backtest summary information.
    """

    ticker: str = Field(..., description="Stock ticker symbol")
    start_date: datetime = Field(..., description="Backtest start date")
    end_date: datetime = Field(..., description="Backtest end date")
    strategy_type: StrategyType = Field(..., description="Strategy type used")
    initial_cash: float = Field(..., description="Initial capital")
    commission: float = Field(..., description="Commission rate")
    status: BacktestStatus = Field(..., description="Current backtest status")

    # Performance summary (only available when completed)
    total_return: Optional[float] = Field(None, description="Total return percentage")
    sharpe_ratio: Optional[float] = Field(None, description="Sharpe ratio")
    max_drawdown: Optional[float] = Field(None, description="Maximum drawdown percentage")
    total_trades: Optional[int] = Field(None, description="Total number of trades")


class BacktestListResponse(PaginatedResponse[BacktestSummary]):
    """
    Schema for paginated backtest list response.
    """
    pass


class TradeResult(SchemaBase):
    """
    Schema for individual trade results.
    """

    date: datetime = Field(..., description="Trade execution date")
    side: str = Field(..., description="Trade side (buy/sell)")
    price: float = Field(..., description="Execution price")
    size: int = Field(..., description="Trade size (shares)")
    commission: float = Field(..., description="Commission paid")
    pnl: Optional[float] = Field(None, description="Profit/Loss for closed trades")


class DailyPosition(SchemaBase):
    """
    Schema for daily position data.
    """

    date: datetime = Field(..., description="Position date")
    position_size: int = Field(..., description="Position size (shares)")
    cash: float = Field(..., description="Available cash")
    equity: float = Field(..., description="Total equity")
    drawdown: Optional[float] = Field(None, description="Current drawdown")


class BacktestMetrics(SchemaBase):
    """
    Schema for backtest performance metrics.
    """

    total_return: float = Field(..., description="Total return percentage")
    annualized_return: Optional[float] = Field(None, description="Annualized return percentage")
    sharpe_ratio: float = Field(..., description="Sharpe ratio")
    max_drawdown: float = Field(..., description="Maximum drawdown percentage")
    win_rate: float = Field(..., description="Win rate percentage")
    avg_trade_return: float = Field(..., description="Average trade return percentage")
    total_trades: int = Field(..., description="Total number of trades")
    winning_trades: int = Field(..., description="Number of winning trades")
    losing_trades: int = Field(..., description="Number of losing trades")

    # Additional metrics
    volatility: Optional[float] = Field(None, description="Portfolio volatility")
    sortino_ratio: Optional[float] = Field(None, description="Sortino ratio")
    calmar_ratio: Optional[float] = Field(None, description="Calmar ratio")
    max_consecutive_losses: Optional[int] = Field(None, description="Maximum consecutive losses")


class EquityCurvePoint(SchemaBase):
    """
    Schema for equity curve data points.
    """

    date: datetime = Field(..., description="Date")
    equity: float = Field(..., description="Portfolio equity value")
    drawdown: float = Field(..., description="Drawdown percentage")
    benchmark: Optional[float] = Field(None, description="Benchmark value (buy & hold)")


class BacktestResponse(IDMixin, DateTimeMixin):
    """
    Schema for detailed backtest results.
    """

    # Basic info
    ticker: str = Field(..., description="Stock ticker symbol")
    start_date: datetime = Field(..., description="Backtest start date")
    end_date: datetime = Field(..., description="Backtest end date")
    strategy_type: StrategyType = Field(..., description="Strategy type used")
    strategy_params: Dict[str, Any] = Field(..., description="Strategy parameters")
    initial_cash: float = Field(..., description="Initial capital")
    commission: float = Field(..., description="Commission rate")
    status: BacktestStatus = Field(..., description="Backtest status")

    # Results (only available when completed)
    metrics: Optional[BacktestMetrics] = Field(None, description="Performance metrics")
    trades: Optional[List[TradeResult]] = Field(None, description="List of executed trades")
    daily_positions: Optional[List[DailyPosition]] = Field(None, description="Daily position data")
    equity_curve: Optional[List[EquityCurvePoint]] = Field(None, description="Equity curve data")

    # Error info (only available when failed)
    error_message: Optional[str] = Field(None, description="Error message if backtest failed")

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "createdAt": "2024-01-15T10:30:00Z",
                    "updatedAt": "2024-01-15T10:35:00Z",
                    "ticker": "AAPL",
                    "startDate": "2023-01-01",
                    "endDate": "2023-12-31",
                    "strategyType": "trend_following",
                    "strategyParams": {"fast": 10, "slow": 30},
                    "initialCash": 100000.0,
                    "commission": 0.001,
                    "status": "completed",
                    "metrics": {
                        "totalReturn": 15.5,
                        "sharpeRatio": 1.2,
                        "maxDrawdown": -8.3,
                        "winRate": 0.65,
                        "avgTradeReturn": 2.1,
                        "totalTrades": 45,
                        "winningTrades": 29,
                        "losingTrades": 16
                    }
                }
            ]
        }
    )


class BacktestRunRequest(SchemaBase):
    """
    Schema for running a backtest (if needed for separate endpoint).
    """

    async_execution: bool = Field(
        default=True,
        description="Whether to run backtest asynchronously"
    )

    notify_on_completion: bool = Field(
        default=False,
        description="Whether to send notification when completed"
    )
