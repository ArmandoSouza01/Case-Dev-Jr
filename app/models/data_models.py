"""
Simplified data models following the original case schema.
"""
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Numeric, Integer, BigInteger, ForeignKey, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Symbol(BaseModel):
    """
    Model for financial symbols - simplified schema.
    symbols(id, ticker, name, exchange, currency, created_at)
    """

    __tablename__ = "symbols"

    ticker = Column(String(20), nullable=False, index=True, comment="Symbol ticker (e.g., AAPL)")
    name = Column(String(255), nullable=False, comment="Full name of the symbol")
    exchange = Column(String(50), nullable=True, comment="Exchange where symbol is traded")
    currency = Column(String(10), nullable=False, default="USD", comment="Trading currency")

    # Relationships
    prices = relationship("Price", back_populates="symbol", cascade="all, delete-orphan", lazy="selectin")
    indicators = relationship("Indicator", back_populates="symbol", cascade="all, delete-orphan", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Symbol(ticker={self.ticker})>"


class Price(BaseModel):
    """
    Model for OHLCV price data - simplified schema.
    prices(id, symbol_id, date, open, high, low, close, volume)
    """

    __tablename__ = "prices"

    symbol_id = Column(
        UUID(as_uuid=True),
        ForeignKey("symbols.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    date = Column(DateTime(timezone=True), nullable=False, index=True, comment="Price date")
    open = Column(Numeric(precision=12, scale=4), nullable=False, comment="Opening price")
    high = Column(Numeric(precision=12, scale=4), nullable=False, comment="Highest price")
    low = Column(Numeric(precision=12, scale=4), nullable=False, comment="Lowest price")
    close = Column(Numeric(precision=12, scale=4), nullable=False, comment="Closing price")
    volume = Column(BigInteger, nullable=True, default=0, comment="Trading volume")

    # Relationships
    symbol = relationship("Symbol", back_populates="prices", lazy="selectin")

    # Constraints
    __table_args__ = (
        Index('idx_price_symbol_date', 'symbol_id', 'date'),
        UniqueConstraint('symbol_id', 'date', name='uq_price_symbol_date'),
    )

    def __repr__(self) -> str:
        return f"<Price(symbol_id={self.symbol_id}, date={self.date}, close={self.close})>"


class Indicator(BaseModel):
    """
    Model for technical indicators - simplified schema.
    indicators(id, symbol_id, date, name, value, params_hash)
    """

    __tablename__ = "indicators"

    symbol_id = Column(
        UUID(as_uuid=True),
        ForeignKey("symbols.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    date = Column(DateTime(timezone=True), nullable=False, index=True, comment="Indicator date")
    name = Column(String(50), nullable=False, index=True, comment="Indicator name (e.g., SMA_20)")
    value = Column(Numeric(precision=12, scale=4), nullable=False, comment="Indicator value")
    params_hash = Column(String(32), nullable=True, comment="MD5 hash of parameters")

    # Relationships
    symbol = relationship("Symbol", back_populates="indicators", lazy="selectin")

    # Constraints
    __table_args__ = (
        Index('idx_indicator_symbol_date_name', 'symbol_id', 'date', 'name'),
        UniqueConstraint('symbol_id', 'date', 'name', name='uq_indicator_symbol_date_name'),
    )

    def __repr__(self) -> str:
        return f"<Indicator(symbol_id={self.symbol_id}, name={self.name}, date={self.date})>"
