"""
Schemas for trading strategy parameters and configurations.
"""
from typing import Optional, List, Dict, Any, Union
from enum import Enum

from pydantic import Field, field_validator, model_validator, ConfigDict
from pydantic.types import PositiveInt, PositiveFloat

from app.schemas.base import SchemaBase


class MLModelType(str, Enum):
    """
    Enumeration for ML model types.
    """
    LOGISTIC_REGRESSION = "logistic_regression"
    RANDOM_FOREST = "random_forest"
    SVM = "svm"
    NEURAL_NETWORK = "neural_network"


class TechnicalIndicator(str, Enum):
    """
    Enumeration for technical indicators used in ML features.
    """
    SMA_20 = "SMA_20"
    SMA_50 = "SMA_50"
    EMA_12 = "EMA_12"
    EMA_26 = "EMA_26"
    RSI_14 = "RSI_14"
    MACD = "MACD"
    BB_20 = "BB_20"
    ATR_14 = "ATR_14"
    STOCH_K = "STOCH_K"
    VOLUME_SMA = "VOLUME_SMA"


class SMACrossParams(SchemaBase):
    """
    Parameters for Simple Moving Average Crossover strategy.
    """
    
    fast: PositiveInt = Field(
        ...,
        ge=1,
        le=50,
        description="Fast SMA period (must be less than slow)",
        examples=[5, 10, 20]
    )
    
    slow: PositiveInt = Field(
        ...,
        ge=2,
        le=200,
        description="Slow SMA period (must be greater than fast)",
        examples=[20, 50, 100]
    )
    
    @model_validator(mode='after')
    def validate_periods(self):
        """Validate that fast period is less than slow period."""
        if self.fast >= self.slow:
            raise ValueError('Fast period must be less than slow period')
        return self
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"fast": 10, "slow": 30},
                {"fast": 20, "slow": 50}
            ]
        }
    )


class BreakoutParams(SchemaBase):
    """
    Parameters for Breakout strategy.
    """
    
    period: PositiveInt = Field(
        ...,
        ge=5,
        le=100,
        description="Lookback period for breakout calculation",
        examples=[20, 30, 50]
    )
    
    threshold: float = Field(
        default=0.02,
        ge=0.001,
        le=0.1,
        description="Breakout threshold as percentage (0.02 = 2%)",
        examples=[0.01, 0.02, 0.05]
    )
    
    volume_filter: bool = Field(
        default=True,
        description="Whether to use volume filter for breakouts"
    )
    
    volume_multiplier: Optional[float] = Field(
        default=1.5,
        ge=1.0,
        le=5.0,
        description="Volume multiplier for volume filter",
        examples=[1.5, 2.0, 3.0]
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "period": 20,
                    "threshold": 0.02,
                    "volumeFilter": True,
                    "volumeMultiplier": 1.5
                }
            ]
        }
    )


class MomentumParams(SchemaBase):
    """
    Parameters for Momentum strategy.
    """
    
    lookback: PositiveInt = Field(
        ...,
        ge=1,
        le=50,
        description="Lookback period for momentum calculation",
        examples=[10, 14, 21]
    )
    
    threshold: float = Field(
        ...,
        ge=0.001,
        le=0.2,
        description="Momentum threshold for signal generation",
        examples=[0.02, 0.05, 0.1]
    )
    
    rsi_period: Optional[PositiveInt] = Field(
        default=14,
        ge=5,
        le=30,
        description="RSI period for momentum confirmation",
        examples=[14, 21]
    )
    
    rsi_overbought: Optional[float] = Field(
        default=70.0,
        ge=60.0,
        le=90.0,
        description="RSI overbought level",
        examples=[70.0, 75.0, 80.0]
    )
    
    rsi_oversold: Optional[float] = Field(
        default=30.0,
        ge=10.0,
        le=40.0,
        description="RSI oversold level",
        examples=[20.0, 25.0, 30.0]
    )
    
    @model_validator(mode='after')
    def validate_rsi_levels(self):
        """Validate RSI levels."""
        if self.rsi_overbought and self.rsi_oversold:
            if self.rsi_overbought <= self.rsi_oversold:
                raise ValueError('RSI overbought level must be greater than oversold level')
        return self
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "lookback": 14,
                    "threshold": 0.05,
                    "rsiPeriod": 14,
                    "rsiOverbought": 70.0,
                    "rsiOversold": 30.0
                }
            ]
        }
    )


class MLFilterParams(SchemaBase):
    """
    Parameters for Machine Learning Filter strategy.
    """
    
    ml_model_type: MLModelType = Field(
        ...,
        description="Type of ML model to use",
        examples=["logistic_regression", "random_forest"],
        alias="model_type"
    )
    
    features: List[TechnicalIndicator] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="List of technical indicators to use as features",
        examples=[["SMA_20", "RSI_14", "MACD"], ["EMA_12", "EMA_26", "BB_20"]]
    )
    
    lookback_window: PositiveInt = Field(
        default=20,
        ge=5,
        le=100,
        description="Lookback window for feature calculation",
        examples=[10, 20, 30]
    )
    
    prediction_threshold: float = Field(
        default=0.6,
        ge=0.5,
        le=0.95,
        description="Prediction probability threshold for signal generation",
        examples=[0.6, 0.7, 0.8]
    )
    
    retrain_frequency: Optional[PositiveInt] = Field(
        default=252,
        ge=30,
        le=1000,
        description="Retrain model every N days (252 = yearly)",
        examples=[63, 126, 252]
    )
    
    train_window: PositiveInt = Field(
        default=500,
        ge=100,
        le=2000,
        description="Training window size in days",
        examples=[252, 500, 1000]
    )
    
    # Model-specific parameters
    ml_model_params: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Model-specific hyperparameters",
        examples=[
            {"C": 1.0, "max_iter": 1000},  # Logistic Regression
            {"n_estimators": 100, "max_depth": 10}  # Random Forest
        ],
        alias="model_params"
    )
    
    @field_validator('features')
    @classmethod
    def validate_unique_features(cls, v: List[TechnicalIndicator]) -> List[TechnicalIndicator]:
        """Ensure features are unique."""
        if len(v) != len(set(v)):
            raise ValueError('Features must be unique')
        return v
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "modelType": "logistic_regression",
                    "features": ["SMA_20", "RSI_14", "MACD"],
                    "lookbackWindow": 20,
                    "predictionThreshold": 0.7,
                    "retrainFrequency": 252,
                    "trainWindow": 500,
                    "modelParams": {
                        "C": 1.0,
                        "max_iter": 1000
                    }
                }
            ]
        }
    )


class MeanReversionParams(SchemaBase):
    """
    Parameters for Mean Reversion strategy.
    """
    
    period: PositiveInt = Field(
        ...,
        ge=5,
        le=100,
        description="Period for mean calculation",
        examples=[20, 30, 50]
    )
    
    std_multiplier: PositiveFloat = Field(
        default=2.0,
        ge=0.5,
        le=5.0,
        description="Standard deviation multiplier for bands",
        examples=[1.5, 2.0, 2.5]
    )
    
    entry_threshold: float = Field(
        default=0.02,
        ge=0.005,
        le=0.1,
        description="Entry threshold as percentage from mean",
        examples=[0.01, 0.02, 0.05]
    )
    
    exit_threshold: float = Field(
        default=0.005,
        ge=0.001,
        le=0.05,
        description="Exit threshold as percentage from mean",
        examples=[0.005, 0.01, 0.02]
    )
    
    @model_validator(mode='after')
    def validate_thresholds(self):
        """Validate that entry threshold is greater than exit threshold."""
        if self.entry_threshold <= self.exit_threshold:
            raise ValueError('Entry threshold must be greater than exit threshold')
        return self
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "period": 20,
                    "stdMultiplier": 2.0,
                    "entryThreshold": 0.02,
                    "exitThreshold": 0.005
                }
            ]
        }
    )


# Union type for all strategy parameters
StrategyParams = Union[
    SMACrossParams,
    BreakoutParams,
    MomentumParams,
    MLFilterParams,
    MeanReversionParams
]


class StrategyAnalysisRequest(SchemaBase):
    """
    Request schema for strategy analysis.
    """
    
    strategy_name: str = Field(
        ...,
        description="Name of the strategy to analyze",
        examples=["sma_cross", "breakout", "momentum"]
    )
    
    ticker: str = Field(
        ...,
        description="Stock ticker symbol",
        examples=["AAPL", "MSFT", "GOOGL"]
    )
    
    start_date: str = Field(
        ...,
        description="Start date for analysis (YYYY-MM-DD)",
        examples=["2023-01-01", "2022-06-01"]
    )
    
    end_date: str = Field(
        ...,
        description="End date for analysis (YYYY-MM-DD)",
        examples=["2023-12-31", "2023-06-30"]
    )
    
    parameters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Strategy-specific parameters"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "strategyName": "sma_cross",
                    "ticker": "AAPL",
                    "startDate": "2023-01-01",
                    "endDate": "2023-12-31",
                    "parameters": {
                        "fast": 10,
                        "slow": 30
                    }
                }
            ]
        }
    )


class StrategySignalResponse(SchemaBase):
    """
    Response schema for strategy signals.
    """
    
    ticker: str = Field(
        ...,
        description="Stock ticker symbol",
        examples=["AAPL", "MSFT", "GOOGL"]
    )
    
    signal: str = Field(
        ...,
        description="Trading signal",
        examples=["BUY", "SELL", "HOLD"]
    )
    
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Signal confidence level",
        examples=[0.75, 0.85, 0.95]
    )
    
    timestamp: str = Field(
        ...,
        description="Signal timestamp",
        examples=["2023-12-01T10:30:00Z"]
    )
    
    parameters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Strategy parameters used"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "ticker": "AAPL",
                    "signal": "BUY",
                    "confidence": 0.85,
                    "timestamp": "2023-12-01T10:30:00Z",
                    "parameters": {
                        "fast": 10,
                        "slow": 30
                    }
                }
            ]
        }
    )


class StrategyConfig(SchemaBase):
    """
    Complete strategy configuration schema.
    """
    
    strategy_type: str = Field(
        ...,
        description="Strategy type identifier",
        examples=["trend_following", "mean_reversion", "ml_strategy"]
    )
    
    parameters: Dict[str, Any] = Field(
        ...,
        description="Strategy-specific parameters"
    )
    
    # Risk management parameters
    max_position_size: Optional[float] = Field(
        default=1.0,
        ge=0.1,
        le=1.0,
        description="Maximum position size as fraction of portfolio",
        examples=[0.5, 0.8, 1.0]
    )
    
    stop_loss: Optional[float] = Field(
        None,
        ge=0.01,
        le=0.5,
        description="Stop loss as percentage (0.05 = 5%)",
        examples=[0.05, 0.1, 0.2]
    )
    
    take_profit: Optional[float] = Field(
        None,
        ge=0.01,
        le=2.0,
        description="Take profit as percentage (0.1 = 10%)",
        examples=[0.1, 0.2, 0.5]
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "strategyType": "trend_following",
                    "parameters": {
                        "fast": 10,
                        "slow": 30
                    },
                    "maxPositionSize": 1.0,
                    "stopLoss": 0.05,
                    "takeProfit": 0.15
                }
            ]
        }
    )
