"""
Schemas for market data operations (symbols, prices, indicators).
"""
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import Field, field_validator, model_validator, ConfigDict
from pydantic.types import PositiveFloat, PositiveInt

from app.schemas.base import SchemaBase, IDMixin, DateTimeMixin, PaginatedResponse
from app.utils.validators import (
    TickerValidator, DateValidator, IndicatorValidator, ValidationError
)


class DataSource(str, Enum):
    """
    Enumeration for data sources.
    """
    YAHOO_FINANCE = "yahoo_finance"
    MANUAL = "manual"
    API = "api"


class SymbolCreate(SchemaBase):
    """
    Schema for creating a new symbol.
    """
    
    ticker: str = Field(
        ...,
        min_length=1,
        max_length=10,
        pattern=r'^[A-Z0-9.-]+$',
        description="Stock ticker symbol (uppercase)",
        examples=["AAPL", "MSFT", "GOOGL", "BTC-USD"]
    )
    
    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Full company or asset name",
        examples=["Apple Inc.", "Microsoft Corporation", "Alphabet Inc."]
    )
    
    exchange: Optional[str] = Field(
        None,
        max_length=50,
        description="Exchange where the symbol is traded",
        examples=["NASDAQ", "NYSE", "LSE"]
    )
    
    currency: str = Field(
        default="USD",
        min_length=3,
        max_length=3,
        pattern=r'^[A-Z]{3}$',
        description="Trading currency (ISO 4217 code)",
        examples=["USD", "EUR", "GBP"]
    )
    
    @field_validator('ticker')
    @classmethod
    def validate_ticker(cls, v: str) -> str:
        """Validate ticker format using comprehensive ticker validator."""
        try:
            return TickerValidator.validate_ticker_format(v)
        except ValidationError as e:
            raise ValueError(str(e))
    
    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v: str) -> str:
        """Validate currency format."""
        return v.upper()
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "ticker": "AAPL",
                    "name": "Apple Inc.",
                    "exchange": "NASDAQ",
                    "currency": "USD"
                }
            ]
        }
    )


class SymbolUpdate(SchemaBase):
    """
    Schema for updating symbol data.
    """

    name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=255,
        description="Full company or asset name",
        examples=["Apple Inc.", "Microsoft Corporation"]
    )

    exchange: Optional[str] = Field(
        None,
        min_length=1,
        max_length=50,
        description="Exchange where the symbol is traded",
        examples=["NASDAQ", "NYSE", "B3"]
    )

    currency: Optional[str] = Field(
        None,
        min_length=3,
        max_length=3,
        pattern=r'^[A-Z]{3}$',
        description="Trading currency (ISO 4217 code)",
        examples=["USD", "EUR", "BRL"]
    )

    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v: Optional[str]) -> Optional[str]:
        """Validate currency format."""
        return v.upper() if v else v

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "Apple Inc. (Updated)",
                    "exchange": "NASDAQ",
                    "currency": "USD"
                }
            ]
        }
    )


class SymbolResponse(IDMixin, DateTimeMixin):
    """
    Schema for symbol response data.
    """
    
    ticker: str = Field(..., description="Stock ticker symbol")
    name: str = Field(..., description="Full company or asset name")
    exchange: Optional[str] = Field(None, description="Exchange")
    currency: str = Field(..., description="Trading currency")
    
    # Additional metadata
    total_prices: Optional[int] = Field(None, description="Number of price records available")
    first_price_date: Optional[date] = Field(None, description="Date of first price record")
    last_price_date: Optional[date] = Field(None, description="Date of last price record")


class SymbolListResponse(PaginatedResponse[SymbolResponse]):
    """
    Schema for paginated symbol list response.
    """
    pass


class PriceData(SchemaBase):
    """
    Schema for OHLCV price data.
    """
    
    date: datetime = Field(..., description="Price date")
    open: PositiveFloat = Field(..., description="Opening price")
    high: PositiveFloat = Field(..., description="Highest price")
    low: PositiveFloat = Field(..., description="Lowest price")
    close: PositiveFloat = Field(..., description="Closing price")
    volume: Optional[int] = Field(None, ge=0, description="Trading volume")
    
    @model_validator(mode='after')
    def validate_price_relationships(self):
        """Validate OHLC price relationships."""
        # High should be >= all other prices
        if self.high < self.open or self.high < self.close or self.high < self.low:
            raise ValueError("High price must be >= Open, Low, and Close prices")

        # Low should be <= all other prices
        if self.low > self.open or self.low > self.close or self.low > self.high:
            raise ValueError("Low price must be <= Open, High, and Close prices")

        # Volume should be reasonable (if provided)
        if self.volume is not None and self.volume < 0:
            raise ValueError("Volume cannot be negative")

        return self
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "date": "2024-01-15",
                    "open": 185.50,
                    "high": 187.25,
                    "low": 184.75,
                    "close": 186.80,
                    "volume": 45678900
                }
            ]
        }
    )


class PriceDataResponse(IDMixin, DateTimeMixin):
    """
    Schema for price data response with metadata.
    """
    
    symbol_id: str = Field(..., description="Symbol UUID")
    ticker: str = Field(..., description="Stock ticker symbol")
    date: datetime = Field(..., description="Price date")
    open: float = Field(..., description="Opening price")
    high: float = Field(..., description="Highest price")
    low: float = Field(..., description="Lowest price")
    close: float = Field(..., description="Closing price")
    volume: Optional[int] = Field(None, description="Trading volume")


class PriceListResponse(PaginatedResponse[PriceDataResponse]):
    """
    Schema for paginated price list response.
    """
    pass


class IndicatorData(SchemaBase):
    """
    Schema for technical indicator data.
    """
    
    date: datetime = Field(..., description="Indicator date")
    name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Indicator name (e.g., SMA_20, RSI_14)",
        examples=["SMA_20", "EMA_12", "RSI_14", "MACD"]
    )
    value: float = Field(..., description="Indicator value")
    params_hash: Optional[str] = Field(
        None,
        max_length=32,
        description="MD5 hash of parameters used to calculate the indicator"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "date": "2024-01-15",
                    "name": "SMA_20",
                    "value": 185.75,
                    "paramsHash": "a1b2c3d4e5f6"
                }
            ]
        }
    )


class IndicatorResponse(IDMixin, DateTimeMixin):
    """
    Schema for indicator response with metadata.
    """
    
    symbol_id: str = Field(..., description="Symbol UUID")
    ticker: str = Field(..., description="Stock ticker symbol")
    date: datetime = Field(..., description="Indicator date")
    name: str = Field(..., description="Indicator name")
    value: float = Field(..., description="Indicator value")
    params_hash: Optional[str] = Field(None, description="Parameters hash")


class IndicatorListResponse(PaginatedResponse[IndicatorResponse]):
    """
    Schema for paginated indicator list response.
    """
    pass


class DataSyncRequest(SchemaBase):
    """
    Schema for requesting data synchronization.
    """
    
    ticker: str = Field(
        ...,
        description="Stock ticker symbol to sync (e.g., AAPL, PETR4.SA)",
        examples=["AAPL", "MSFT", "PETR4.SA"]
    )
    
    start_date: Optional[date] = Field(
        None,
        description="Start date for sync (if None, sync all available data)",
        examples=["2023-01-01"]
    )
    
    end_date: Optional[date] = Field(
        None,
        description="End date for sync (if None, sync until today)",
        examples=["2023-12-31"]
    )
    
    source: DataSource = Field(
        default=DataSource.YAHOO_FINANCE,
        description="Data source to use for synchronization"
    )
    
    force_update: bool = Field(
        default=False,
        description="Whether to force update existing data"
    )

    @field_validator('ticker')
    @classmethod
    def validate_ticker(cls, v: str) -> str:
        """Validate ticker format."""
        try:
            return TickerValidator.validate_ticker_format(v)
        except ValidationError as e:
            raise ValueError(str(e))

    @model_validator(mode='after')
    def validate_date_range(self):
        """Validate date range if both dates are provided."""
        if self.start_date and self.end_date:
            try:
                DateValidator.validate_date_range(
                    self.start_date, self.end_date, context="data_sync"
                )
            except ValidationError as e:
                raise ValueError(str(e))
        return self

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "ticker": "AAPL",
                    "start_date": "2024-01-01",
                    "end_date": "2024-01-31",
                    "source": "yahoo_finance",
                    "force_update": False
                },
                {
                    "ticker": "MSFT",
                    "start_date": "2024-02-01",
                    "end_date": "2024-02-29",
                    "source": "yahoo_finance"
                }
            ]
        }
    )


class DataUpdateRequest(SchemaBase):
    """
    Schema for requesting indicator calculations/updates.
    """
    
    ticker: str = Field(
        ...,
        description="Stock ticker symbol (e.g., AAPL, PETR4.SA)",
        examples=["AAPL", "MSFT", "PETR4.SA"]
    )
    
    indicators: List[str] = Field(
        ...,
        min_length=1,
        description="List of indicators to calculate",
        examples=[["SMA_20", "EMA_12", "RSI_14"], ["MACD", "BB_20"]]
    )
    
    start_date: Optional[date] = Field(
        None,
        description="Start date for calculations",
        examples=["2023-01-01"]
    )
    
    end_date: Optional[date] = Field(
        None,
        description="End date for calculations",
        examples=["2023-12-31"]
    )
    
    recalculate: bool = Field(
        default=False,
        description="Whether to recalculate existing indicators"
    )

    @field_validator('ticker')
    @classmethod
    def validate_ticker(cls, v: str) -> str:
        """Validate ticker format."""
        try:
            return TickerValidator.validate_ticker_format(v)
        except ValidationError as e:
            raise ValueError(str(e))

    @field_validator('indicators')
    @classmethod
    def validate_indicators(cls, v: List[str]) -> List[str]:
        """Validate indicator names using comprehensive indicator validator."""
        try:
            return IndicatorValidator.validate_indicators(v)
        except ValidationError as e:
            raise ValueError(str(e))
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "ticker": "AAPL",
                    "indicators": ["SMA_20", "RSI_14", "MACD"],
                    "start_date": "2024-01-01",
                    "end_date": "2024-01-31",
                    "recalculate": False
                },
                {
                    "ticker": "TSLA",
                    "indicators": ["EMA_12", "EMA_26"],
                    "start_date": "2024-01-01",
                    "end_date": "2024-01-15"
                }
            ]
        }
    )


class DataSyncResponse(SchemaBase):
    """
    Schema for data synchronization response.
    """
    
    ticker: str = Field(..., description="Synchronized ticker")
    records_added: int = Field(..., description="Number of new records added")
    records_updated: int = Field(..., description="Number of records updated")
    date_range: Dict[str, Optional[date]] = Field(
        ...,
        description="Date range of synchronized data"
    )
    source: DataSource = Field(..., description="Data source used")
    duration_seconds: float = Field(..., description="Sync duration in seconds")
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "ticker": "AAPL",
                    "recordsAdded": 252,
                    "recordsUpdated": 0,
                    "dateRange": {
                        "start": "2023-01-01",
                        "end": "2023-12-31"
                    },
                    "source": "yahoo_finance",
                    "durationSeconds": 3.45
                }
            ]
        }
    )
