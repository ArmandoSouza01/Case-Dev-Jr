#!/usr/bin/env python3
"""Test script to insert sample price data."""

import asyncio
import sys
import os
from datetime import datetime, date
from decimal import Decimal

# Add app to path
sys.path.append('/app')

from app.core.database import engine
from app.models.data_models import Symbol, Price
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, insert
from sqlalchemy.dialects.postgresql import insert as pg_insert

async def insert_test_data():
    """Insert test price data for AAPL."""
    async with AsyncSession(engine) as session:
        try:
            # Get AAPL symbol
            result = await session.execute(select(Symbol).where(Symbol.ticker == 'AAPL'))
            symbol = result.scalar_one_or_none()

            if not symbol:
                print("AAPL symbol not found!")
                return

            print(f"Found symbol: {symbol.ticker} - ID: {symbol.id}")

            # Test price data for AAPL
            test_prices = [
                {
                    'symbol_id': symbol.id,
                    'date': datetime(2024, 1, 2),
                    'open': Decimal('185.64'),
                    'high': Decimal('186.95'),
                    'low': Decimal('185.00'),
                    'close': Decimal('186.15'),
                    'volume': 52428100,
                    'created_at': datetime.utcnow(),
                    'updated_at': datetime.utcnow()
                },
                {
                    'symbol_id': symbol.id,
                    'date': datetime(2024, 1, 3),
                    'open': Decimal('186.54'),
                    'high': Decimal('187.95'),
                    'low': Decimal('185.50'),
                    'close': Decimal('187.25'),
                    'volume': 45329200,
                    'created_at': datetime.utcnow(),
                    'updated_at': datetime.utcnow()
                },
                {
                    'symbol_id': symbol.id,
                    'date': datetime(2024, 1, 4),
                    'open': Decimal('187.25'),
                    'high': Decimal('188.44'),
                    'low': Decimal('186.40'),
                    'close': Decimal('188.10'),
                    'volume': 38274500,
                    'created_at': datetime.utcnow(),
                    'updated_at': datetime.utcnow()
                }
            ]

            # Use PostgreSQL upsert
            stmt = pg_insert(Price).values(test_prices)
            stmt = stmt.on_conflict_do_update(
                index_elements=['symbol_id', 'date'],
                set_={
                    'open': stmt.excluded.open,
                    'high': stmt.excluded.high,
                    'low': stmt.excluded.low,
                    'close': stmt.excluded.close,
                    'volume': stmt.excluded.volume,
                    'updated_at': stmt.excluded.updated_at
                }
            )

            result = await session.execute(stmt)
            await session.commit()

            print(f"Successfully inserted {len(test_prices)} price records for AAPL!")

            # Verify data was inserted
            verify_result = await session.execute(
                select(Price).where(Price.symbol_id == symbol.id).order_by(Price.date)
            )
            prices = verify_result.scalars().all()
            print(f"Total price records for AAPL: {len(prices)}")

            if prices:
                print("Sample data:")
                for price in prices[:3]:
                    print(f"  {price.date.date()}: Open={price.open}, Close={price.close}, Volume={price.volume}")

        except Exception as e:
            print(f"Error: {e}")
            await session.rollback()
            raise

if __name__ == "__main__":
    asyncio.run(insert_test_data())