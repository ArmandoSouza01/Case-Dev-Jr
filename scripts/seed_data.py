#!/usr/bin/env python3
"""
Seed script to populate database with initial data.
"""
import asyncio
import sys
import os
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import AsyncSessionLocal, init_database
from app.models.data_models import Symbol
from app.core.config import settings
from sqlalchemy import text


async def seed_symbols():
    """Seed database with initial symbols."""
    print("🌱 Seeding symbols...")
    
    # Brazilian stocks
    br_symbols = [
        ("PETR4.SA", "Petrobras PN", "Energy", "BRL"),
        ("VALE3.SA", "Vale ON", "Materials", "BRL"),
        ("ITUB4.SA", "Itaú Unibanco PN", "Financial", "BRL"),
        ("BBDC4.SA", "Bradesco PN", "Financial", "BRL"),
        ("ABEV3.SA", "Ambev ON", "Consumer Staples", "BRL"),
        ("WEGE3.SA", "WEG ON", "Industrials", "BRL"),
        ("MGLU3.SA", "Magazine Luiza ON", "Consumer Discretionary", "BRL"),
        ("VVAR3.SA", "Via Varejo ON", "Consumer Discretionary", "BRL"),
        ("SUZB3.SA", "Suzano ON", "Materials", "BRL"),
        ("JBSS3.SA", "JBS ON", "Consumer Staples", "BRL"),
    ]
    
    # US stocks
    us_symbols = [
        ("AAPL", "Apple Inc", "Technology", "USD"),
        ("MSFT", "Microsoft Corp", "Technology", "USD"),
        ("GOOGL", "Alphabet Inc", "Technology", "USD"),
        ("AMZN", "Amazon.com Inc", "Consumer Discretionary", "USD"),
        ("TSLA", "Tesla Inc", "Consumer Discretionary", "USD"),
        ("NVDA", "NVIDIA Corp", "Technology", "USD"),
        ("META", "Meta Platforms Inc", "Technology", "USD"),
        ("NFLX", "Netflix Inc", "Communication Services", "USD"),
        ("SPY", "SPDR S&P 500 ETF", "ETF", "USD"),
        ("QQQ", "Invesco QQQ ETF", "ETF", "USD"),
    ]
    
    all_symbols = br_symbols + us_symbols
    
    async with AsyncSessionLocal() as session:
        try:
            # Check if symbols already exist
            existing_count = await session.execute(text("SELECT COUNT(*) FROM symbols"))
            count = existing_count.scalar()
            
            if count > 0:
                print(f"⚠️  Database already has {count} symbols. Skipping seed.")
                return
            
            # Insert symbols
            for ticker, name, sector, currency in all_symbols:
                symbol = Symbol(
                    ticker=ticker,
                    name=name,
                    sector=sector,
                    currency=currency,
                    is_active=True,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                session.add(symbol)
            
            await session.commit()
            print(f"✅ Successfully seeded {len(all_symbols)} symbols")
            
        except Exception as e:
            await session.rollback()
            print(f"❌ Error seeding symbols: {e}")
            raise


async def main():
    """Main seed function."""
    print("🚀 Starting database seed...")
    print(f"📊 Environment: {settings.ENVIRONMENT}")
    print(f"🗄️  Database: {settings.POSTGRES_DB}")
    
    try:
        # Initialize database (create tables if needed)
        await init_database()
        
        # Seed data
        await seed_symbols()
        
        print("🎉 Database seed completed successfully!")
        
    except Exception as e:
        print(f"💥 Seed failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
