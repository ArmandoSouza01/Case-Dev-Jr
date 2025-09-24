#!/usr/bin/env python3
"""
Database seeding script for Trading Backtest System.

This script populates the database with sample data for testing and development:
- Sample symbols (stocks)
- Sample price data
- Sample technical indicators

Usage:
    python scripts/seed_database.py [--clear]

Options:
    --clear    Clear existing data before seeding
"""

import asyncio
import argparse
import sys
import os
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Dict, Any
import random

# Add the parent directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.database import get_async_session
from app.models.data_models import Symbol, Price, Indicator
from app.models.backtest_models import Backtest, BacktestStatus, StrategyType
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete, select


class DatabaseSeeder:
    """Database seeding utility class."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def clear_data(self):
        """Clear existing data from all tables."""
        print("🗑️  Clearing existing data...")

        # Clear in correct order due to foreign key constraints
        tables = [Indicator, Price, Symbol, Backtest]

        for table in tables:
            await self.session.execute(delete(table))

        await self.session.commit()
        print("✅ Data cleared successfully")

    async def seed_symbols(self):
        """Seed sample symbols."""
        print("📈 Seeding symbols...")

        symbols_data = [
            # US Stocks
            {"ticker": "AAPL", "name": "Apple Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "GOOGL", "name": "Alphabet Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "MSFT", "name": "Microsoft Corporation", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "AMZN", "name": "Amazon.com Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "TSLA", "name": "Tesla Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "NVDA", "name": "NVIDIA Corporation", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "META", "name": "Meta Platforms Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "NFLX", "name": "Netflix Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "AMD", "name": "Advanced Micro Devices Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "INTC", "name": "Intel Corporation", "exchange": "NASDAQ", "currency": "USD"},

            # Brazilian Stocks
            {"ticker": "PETR4.SA", "name": "Petróleo Brasileiro S.A.", "exchange": "B3", "currency": "BRL"},
            {"ticker": "VALE3.SA", "name": "Vale S.A.", "exchange": "B3", "currency": "BRL"},
            {"ticker": "ITUB4.SA", "name": "Itaú Unibanco Holding S.A.", "exchange": "B3", "currency": "BRL"},
            {"ticker": "BBDC4.SA", "name": "Banco Bradesco S.A.", "exchange": "B3", "currency": "BRL"},
            {"ticker": "ABEV3.SA", "name": "Ambev S.A.", "exchange": "B3", "currency": "BRL"},
            {"ticker": "WEGE3.SA", "name": "WEG S.A.", "exchange": "B3", "currency": "BRL"},
            {"ticker": "MGLU3.SA", "name": "Magazine Luiza S.A.", "exchange": "B3", "currency": "BRL"},
            {"ticker": "LREN3.SA", "name": "Lojas Renner S.A.", "exchange": "B3", "currency": "BRL"},

            # Crypto pairs
            {"ticker": "BTC-USD", "name": "Bitcoin USD", "exchange": "CRYPTO", "currency": "USD"},
            {"ticker": "ETH-USD", "name": "Ethereum USD", "exchange": "CRYPTO", "currency": "USD"},
            {"ticker": "ADA-USD", "name": "Cardano USD", "exchange": "CRYPTO", "currency": "USD"},

            # ETFs
            {"ticker": "SPY", "name": "SPDR S&P 500 ETF Trust", "exchange": "ARCA", "currency": "USD"},
            {"ticker": "QQQ", "name": "Invesco QQQ Trust", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "VTI", "name": "Vanguard Total Stock Market ETF", "exchange": "ARCA", "currency": "USD"},
        ]

        symbols = []
        for data in symbols_data:
            symbol = Symbol(**data)
            symbols.append(symbol)
            self.session.add(symbol)

        await self.session.commit()
        print(f"✅ Created {len(symbols)} symbols")
        return symbols

    async def seed_price_data(self, symbols: List[Symbol]):
        """Seed sample price data for symbols."""
        print("💰 Seeding price data...")

        # Generate data for last 2 years
        end_date = datetime.now()
        start_date = end_date - timedelta(days=730)

        total_prices = 0

        for symbol in symbols[:10]:  # Limit to first 10 symbols to avoid too much data
            print(f"  📊 Generating data for {symbol.ticker}")

            # Generate realistic price data using random walk
            current_date = start_date
            base_price = self._get_base_price(symbol.ticker)

            prices = []
            while current_date <= end_date:
                # Skip weekends for stock data
                if symbol.currency != "USD" or current_date.weekday() < 5:
                    price_data = self._generate_daily_price(base_price, len(prices))

                    price = Price(
                        symbol_id=symbol.id,
                        date=current_date,
                        open=Decimal(str(round(price_data['open'], 4))),
                        high=Decimal(str(round(price_data['high'], 4))),
                        low=Decimal(str(round(price_data['low'], 4))),
                        close=Decimal(str(round(price_data['close'], 4))),
                        volume=price_data['volume']
                    )
                    prices.append(price)
                    base_price = price_data['close']  # Update base for next day

                current_date += timedelta(days=1)

            # Batch insert prices
            self.session.add_all(prices)
            total_prices += len(prices)

        await self.session.commit()
        print(f"✅ Created {total_prices} price records")

    async def seed_indicators(self, symbols: List[Symbol]):
        """Seed sample technical indicators."""
        print("📊 Seeding technical indicators...")

        # Get symbols with price data
        symbols_with_prices = []
        for symbol in symbols[:5]:  # Limit to first 5 symbols
            result = await self.session.execute(
                select(Price).where(Price.symbol_id == symbol.id).limit(1)
            )
            if result.scalar_one_or_none():
                symbols_with_prices.append(symbol)

        total_indicators = 0
        indicator_types = ['SMA_20', 'SMA_50', 'RSI_14', 'MACD', 'BB_UPPER', 'BB_LOWER']

        for symbol in symbols_with_prices:
            print(f"  📈 Generating indicators for {symbol.ticker}")

            # Get price data for this symbol
            result = await self.session.execute(
                select(Price).where(Price.symbol_id == symbol.id).order_by(Price.date)
            )
            prices = result.scalars().all()

            for indicator_type in indicator_types:
                indicators = []
                for i, price in enumerate(prices[20:]):  # Skip first 20 for moving averages
                    value = self._generate_indicator_value(indicator_type, prices, i + 20)

                    indicator = Indicator(
                        symbol_id=symbol.id,
                        date=price.date,
                        name=indicator_type,
                        value=Decimal(str(round(value, 4)))
                    )
                    indicators.append(indicator)

                self.session.add_all(indicators)
                total_indicators += len(indicators)

        await self.session.commit()
        print(f"✅ Created {total_indicators} indicator records")

    async def seed_sample_backtests(self, symbols: List[Symbol]):
        """Seed sample backtests for testing."""
        print("🎯 Seeding sample backtests...")

        sample_backtests = [
            {
                "ticker": "AAPL",
                "start_date": datetime(2024, 1, 1),
                "end_date": datetime(2024, 6, 30),
                "strategy_type": StrategyType.TREND_FOLLOWING,
                "strategy_params_json": {"fast": 10, "slow": 30},
                "initial_cash": 100000.0,
                "commission": 0.001,
                "status": BacktestStatus.PENDING
            },
            {
                "ticker": "TSLA",
                "start_date": datetime(2024, 1, 1),
                "end_date": datetime(2024, 3, 31),
                "strategy_type": StrategyType.MEAN_REVERSION,
                "strategy_params_json": {"period": 20, "std_dev": 2},
                "initial_cash": 50000.0,
                "commission": 0.002,
                "status": BacktestStatus.PENDING
            },
            {
                "ticker": "PETR4.SA",
                "start_date": datetime(2023, 1, 1),
                "end_date": datetime(2023, 12, 31),
                "strategy_type": StrategyType.SMA_CROSS,
                "strategy_params_json": {"fast_period": 10, "slow_period": 30},
                "initial_cash": 75000.0,
                "commission": 0.001,
                "status": BacktestStatus.PENDING
            },
            {
                "ticker": "NVDA",
                "start_date": datetime(2024, 6, 1),
                "end_date": datetime(2024, 9, 30),
                "strategy_type": StrategyType.MOMENTUM,
                "strategy_params_json": {"lookback": 14, "threshold": 0.02},
                "initial_cash": 200000.0,
                "commission": 0.001,
                "status": BacktestStatus.PENDING
            }
        ]

        backtests = []
        for data in sample_backtests:
            # Remove error_message field if present (will be added by migration later)
            data_copy = data.copy()
            data_copy.pop('error_message', None)
            backtest = Backtest(**data_copy)
            backtests.append(backtest)
            self.session.add(backtest)

        await self.session.commit()
        print(f"✅ Created {len(backtests)} sample backtests")

    def _get_base_price(self, ticker: str) -> float:
        """Get realistic base price for ticker."""
        base_prices = {
            "AAPL": 180.0,
            "GOOGL": 140.0,
            "MSFT": 350.0,
            "AMZN": 140.0,
            "TSLA": 200.0,
            "NVDA": 450.0,
            "META": 320.0,
            "NFLX": 450.0,
            "AMD": 110.0,
            "INTC": 35.0,
            "PETR4.SA": 35.0,
            "VALE3.SA": 65.0,
            "BTC-USD": 45000.0,
            "ETH-USD": 2500.0,
            "SPY": 450.0
        }
        return base_prices.get(ticker, 100.0)

    def _generate_daily_price(self, base_price: float, day_num: int) -> Dict[str, Any]:
        """Generate realistic OHLCV data for a day."""
        # Add some trend and volatility
        trend = 0.0002  # Small upward trend
        volatility = 0.02

        # Random walk with trend
        change = random.gauss(trend, volatility)
        new_close = base_price * (1 + change)

        # Generate OHLC around close
        daily_range = abs(change) * random.uniform(1.5, 3.0)
        high = new_close + (daily_range * random.uniform(0.3, 0.7))
        low = new_close - (daily_range * random.uniform(0.3, 0.7))
        open_price = low + (high - low) * random.uniform(0.2, 0.8)

        # Ensure OHLC relationships are maintained
        high = max(high, open_price, new_close)
        low = min(low, open_price, new_close)

        # Generate volume (higher on bigger moves)
        base_volume = 1000000
        volume_multiplier = 1 + abs(change) * 5
        volume = int(base_volume * volume_multiplier * random.uniform(0.5, 2.0))

        return {
            "open": open_price,
            "high": high,
            "low": low,
            "close": new_close,
            "volume": volume
        }

    def _generate_indicator_value(self, indicator_type: str, prices: List[Price], index: int) -> float:
        """Generate realistic indicator values."""
        if indicator_type == "SMA_20":
            # Simple moving average of last 20 closes
            recent_prices = [float(p.close) for p in prices[max(0, index-19):index+1]]
            return sum(recent_prices) / len(recent_prices)

        elif indicator_type == "SMA_50":
            # Simple moving average of last 50 closes
            recent_prices = [float(p.close) for p in prices[max(0, index-49):index+1]]
            return sum(recent_prices) / len(recent_prices)

        elif indicator_type == "RSI_14":
            # Simplified RSI calculation
            return random.uniform(20, 80)

        elif indicator_type == "MACD":
            # Simplified MACD
            return random.uniform(-2, 2)

        elif indicator_type in ["BB_UPPER", "BB_LOWER"]:
            # Bollinger bands around SMA_20
            sma = self._generate_indicator_value("SMA_20", prices, index)
            std_dev = sma * 0.02  # Simplified standard deviation
            if indicator_type == "BB_UPPER":
                return sma + (2 * std_dev)
            else:
                return sma - (2 * std_dev)

        return 0.0


async def main():
    """Main seeding function."""
    parser = argparse.ArgumentParser(description="Seed the trading database with sample data")
    parser.add_argument("--clear", action="store_true", help="Clear existing data before seeding")
    args = parser.parse_args()

    print("🌱 Starting database seeding...")

    async for session in get_async_session():
        try:
            seeder = DatabaseSeeder(session)

            if args.clear:
                await seeder.clear_data()

            # Seed data in order
            symbols = await seeder.seed_symbols()
            await seeder.seed_price_data(symbols)
            await seeder.seed_indicators(symbols)
            await seeder.seed_sample_backtests(symbols)

            print("\n🎉 Database seeding completed successfully!")
            print("\n📋 Summary:")
            print(f"   • {len(symbols)} symbols created")
            print(f"   • Price data generated for 10 symbols (2 years)")
            print(f"   • Technical indicators generated for 5 symbols")
            print(f"   • 4 sample backtests created")
            print("\n💡 You can now:")
            print("   • Test the API endpoints with real data")
            print("   • Run backtests on the sample data")
            print("   • Use the visualization notebook with sample backtests")

        except Exception as e:
            print(f"❌ Error during seeding: {e}")
            raise
        finally:
            await session.close()


if __name__ == "__main__":
    asyncio.run(main())