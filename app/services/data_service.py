"""
Data services for market data management and technical indicators.
"""
import asyncio
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any, Tuple
import hashlib

import yfinance as yf
import pandas as pd
# import ta  # Temporarily disabled - will implement basic indicators manually
from sqlalchemy import select, and_, or_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.data_models import Symbol, Price, Indicator
from app.schemas.data_schemas import (
    SymbolCreate, SymbolUpdate, SymbolResponse, PriceData, IndicatorData,
    DataSyncRequest, DataUpdateRequest, DataSyncResponse
)
from app.services.base import (
    BaseService, BaseRepository, DataServiceException, ExternalAPIError,
    NotFoundError, cache_service
)


class SymbolRepository(BaseRepository[Symbol]):
    """Repository for Symbol operations."""
    
    def get_model_class(self) -> type:
        return Symbol
    
    async def get_by_ticker(self, ticker: str) -> Optional[Symbol]:
        """Get symbol by ticker."""
        try:
            result = await self.db.execute(
                select(Symbol).where(Symbol.ticker == ticker.upper())
            )
            return result.scalar_one_or_none()
        except Exception as e:
            self.logger.error(f"Error getting symbol by ticker {ticker}: {e}")
            raise DataServiceException(f"Failed to get symbol: {e}")
    
    async def search_symbols(self, query: str, limit: int = 10) -> List[Symbol]:
        """Search symbols by ticker or name."""
        try:
            search_term = f"%{query.upper()}%"
            result = await self.db.execute(
                select(Symbol).where(
                    or_(
                        Symbol.ticker.ilike(search_term),
                        Symbol.name.ilike(search_term)
                    )
                ).limit(limit)
            )
            return result.scalars().all()
        except Exception as e:
            self.logger.error(f"Error searching symbols with query {query}: {e}")
            raise DataServiceException(f"Failed to search symbols: {e}")


class PriceRepository(BaseRepository[Price]):
    """Repository for Price operations."""
    
    def get_model_class(self) -> type:
        return Price
    
    async def get_price_range(
        self,
        symbol_id: str,
        start_date: date,
        end_date: date
    ) -> List[Price]:
        """Get prices for a symbol within date range."""
        try:
            result = await self.db.execute(
                select(Price).where(
                    and_(
                        Price.symbol_id == symbol_id,
                        Price.date >= start_date,
                        Price.date <= end_date
                    )
                ).order_by(Price.date)
            )
            return result.scalars().all()
        except Exception as e:
            self.logger.error(f"Error getting price range for symbol {symbol_id}: {e}")
            raise DataServiceException(f"Failed to get price range: {e}")
    
    async def get_latest_price_date(self, symbol_id: str) -> Optional[date]:
        """Get the latest price date for a symbol."""
        try:
            result = await self.db.execute(
                select(Price.date).where(
                    Price.symbol_id == symbol_id
                ).order_by(Price.date.desc()).limit(1)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            self.logger.error(f"Error getting latest price date for symbol {symbol_id}: {e}")
            return None
    
    async def upsert_prices(self, prices: List[Dict[str, Any]]) -> int:
        """Upsert prices (insert or update on conflict)."""
        try:
            if not prices:
                return 0
            
            stmt = insert(Price).values(prices)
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
            
            result = await self.db.execute(stmt)
            await self.db.commit()
            return result.rowcount
        except Exception as e:
            await self.db.rollback()
            self.logger.error(f"Error upserting prices: {e}")
            raise DataServiceException(f"Failed to upsert prices: {e}")


class IndicatorRepository(BaseRepository[Indicator]):
    """Repository for Indicator operations."""
    
    def get_model_class(self) -> type:
        return Indicator
    
    async def get_indicators(
        self,
        symbol_id: str,
        indicator_name: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Indicator]:
        """Get indicators for a symbol."""
        try:
            query = select(Indicator).where(
                and_(
                    Indicator.symbol_id == symbol_id,
                    Indicator.name == indicator_name
                )
            )
            
            if start_date:
                query = query.where(Indicator.date >= start_date)
            if end_date:
                query = query.where(Indicator.date <= end_date)
            
            query = query.order_by(Indicator.date)
            result = await self.db.execute(query)
            return result.scalars().all()
        except Exception as e:
            self.logger.error(f"Error getting indicators: {e}")
            raise DataServiceException(f"Failed to get indicators: {e}")
    
    async def upsert_indicators(self, indicators: List[Dict[str, Any]]) -> int:
        """Upsert indicators (insert or update on conflict)."""
        try:
            if not indicators:
                return 0
            
            stmt = insert(Indicator).values(indicators)
            stmt = stmt.on_conflict_do_update(
                index_elements=['symbol_id', 'date', 'name'],
                set_={
                    'value': stmt.excluded.value,
                    'params_hash': stmt.excluded.params_hash,
                    'updated_at': stmt.excluded.updated_at
                }
            )
            
            result = await self.db.execute(stmt)
            await self.db.commit()
            return result.rowcount
        except Exception as e:
            await self.db.rollback()
            self.logger.error(f"Error upserting indicators: {e}")
            raise DataServiceException(f"Failed to upsert indicators: {e}")


class YahooFinanceService(BaseService):
    """Service for Yahoo Finance data integration."""
    
    def __init__(self, db_session: Optional[AsyncSession] = None):
        super().__init__(db_session)
        self.cache_ttl = 3600  # 1 hour cache
    
    async def download_price_data(
        self,
        ticker: str,
        start_date: date,
        end_date: date,
        interval: str = "1d"
    ) -> pd.DataFrame:
        """Download price data from Yahoo Finance."""
        try:
            # Check cache first
            cache_key = f"yf_data_{ticker}_{start_date}_{end_date}_{interval}"
            cached_data = cache_service.get(cache_key)
            if cached_data is not None:
                self.log_info("Using cached data", ticker=ticker)
                return cached_data
            
            self.log_info("Downloading data from Yahoo Finance", 
                         ticker=ticker, start_date=start_date, end_date=end_date)
            
            # Download data using yfinance
            yf_ticker = yf.Ticker(ticker)
            data = yf_ticker.history(
                start=start_date,
                end=end_date + timedelta(days=1),  # Include end date
                interval=interval,
                auto_adjust=True,
                prepost=False
            )
            
            if data.empty:
                raise ExternalAPIError(f"No data found for ticker {ticker}")
            
            # Clean and prepare data
            data = data.reset_index()
            data.columns = [col.lower() for col in data.columns]
            
            # Ensure required columns exist
            required_cols = ['date', 'open', 'high', 'low', 'close', 'volume']
            for col in required_cols:
                if col not in data.columns:
                    if col == 'volume':
                        data[col] = 0  # Default volume to 0 if not available
                    else:
                        raise ExternalAPIError(f"Missing required column: {col}")
            
            # Cache the data
            cache_service.set(cache_key, data, self.cache_ttl)
            
            self.log_info("Successfully downloaded data", 
                         ticker=ticker, records=len(data))
            return data
            
        except Exception as e:
            self.log_error("Failed to download data from Yahoo Finance", 
                          error=e, ticker=ticker)
            raise ExternalAPIError(f"Yahoo Finance API error: {e}")
    
    async def validate_ticker(self, ticker: str) -> bool:
        """Validate ticker format (simplified for demo)."""
        # Basic validation: ticker should be alphanumeric, 1-10 chars, uppercase
        return (len(ticker) >= 1 and len(ticker) <= 10 and
                ticker.replace('.', '').replace('-', '').isalnum())
    
    async def get_ticker_info(self, ticker: str) -> Dict[str, Any]:
        """Get ticker information from Yahoo Finance."""
        try:
            yf_ticker = yf.Ticker(ticker)
            info = yf_ticker.info
            
            return {
                'symbol': info.get('symbol', ticker),
                'name': info.get('longName', info.get('shortName', '')),
                'exchange': info.get('exchange', ''),
                'currency': info.get('currency', 'USD'),
                'sector': info.get('sector', ''),
                'industry': info.get('industry', ''),
                'market_cap': info.get('marketCap'),
                'description': info.get('longBusinessSummary', '')
            }
        except Exception as e:
            self.log_error("Failed to get ticker info", error=e, ticker=ticker)
            raise ExternalAPIError(f"Failed to get ticker info: {e}")


class SymbolService(BaseService):
    """Service for symbol management."""
    
    def __init__(self, db_session: Optional[AsyncSession] = None):
        super().__init__(db_session)
        self.symbol_repo = SymbolRepository(db_session)
        self.yf_service = YahooFinanceService(db_session)
    
    async def create_symbol(self, symbol_data: SymbolCreate) -> SymbolResponse:
        """Create a new symbol."""
        try:
            # Check if symbol already exists
            existing = await self.symbol_repo.get_by_ticker(symbol_data.ticker)
            if existing:
                raise DataServiceException(f"Symbol {symbol_data.ticker} already exists")
            
            # Validate ticker with Yahoo Finance
            is_valid = await self.yf_service.validate_ticker(symbol_data.ticker)
            if not is_valid:
                raise DataServiceException(f"Invalid ticker: {symbol_data.ticker}")
            
            # Get additional info from Yahoo Finance
            try:
                ticker_info = await self.yf_service.get_ticker_info(symbol_data.ticker)
                # Update symbol data with Yahoo Finance info if not provided
                if not symbol_data.name and ticker_info.get('name'):
                    symbol_data.name = ticker_info['name']
                if not symbol_data.exchange and ticker_info.get('exchange'):
                    symbol_data.exchange = ticker_info['exchange']
                if symbol_data.currency == 'USD' and ticker_info.get('currency'):
                    symbol_data.currency = ticker_info['currency']
            except Exception as e:
                self.log_warning("Could not get ticker info from Yahoo Finance", 
                               error=e, ticker=symbol_data.ticker)
            
            # Create symbol
            symbol = await self.symbol_repo.create(symbol_data)
            
            self.log_info("Symbol created successfully",
                         ticker=symbol.ticker, symbol_id=symbol.id)

            return SymbolResponse(
                id=str(symbol.id),
                ticker=symbol.ticker,
                name=symbol.name,
                exchange=symbol.exchange,
                currency=symbol.currency,
                created_at=symbol.created_at,
                updated_at=symbol.updated_at
            )
            
        except DataServiceException:
            raise
        except Exception as e:
            self.log_error("Failed to create symbol", error=e, ticker=symbol_data.ticker)
            raise DataServiceException(f"Failed to create symbol: {e}")
    
    async def get_symbol_by_ticker(self, ticker: str) -> Optional[SymbolResponse]:
        """Get symbol by ticker."""
        try:
            symbol = await self.symbol_repo.get_by_ticker(ticker)
            if not symbol:
                return None
            
            return SymbolResponse(
                id=str(symbol.id),
                ticker=symbol.ticker,
                name=symbol.name,
                exchange=symbol.exchange,
                currency=symbol.currency,
                created_at=symbol.created_at,
                updated_at=symbol.updated_at
            )
        except Exception as e:
            self.log_error("Failed to get symbol by ticker", error=e, ticker=ticker)
            raise DataServiceException(f"Failed to get symbol: {e}")
    
    async def list_symbols(self, skip: int = 0, limit: int = 100, filters: dict = None) -> List[SymbolResponse]:
        """List symbols with pagination and filters."""
        try:
            # For now, use search with empty query to get all symbols
            symbols = await self.symbol_repo.search_symbols("", limit + skip)
            # Apply pagination
            paginated_symbols = symbols[skip:skip + limit] if symbols else []
            return [SymbolResponse(
                id=str(symbol.id),
                ticker=symbol.ticker,
                name=symbol.name,
                exchange=symbol.exchange,
                currency=symbol.currency,
                created_at=symbol.created_at,
                updated_at=symbol.updated_at
            ) for symbol in paginated_symbols]
        except Exception as e:
            self.log_error("Failed to list symbols", error=e, filters=filters)
            raise DataServiceException(f"Failed to list symbols: {e}")

    async def search_symbols(self, query: str, limit: int = 10) -> List[SymbolResponse]:
        """Search symbols."""
        try:
            symbols = await self.symbol_repo.search_symbols(query, limit)
            return [SymbolResponse(
                id=str(symbol.id),
                ticker=symbol.ticker,
                name=symbol.name,
                exchange=symbol.exchange,
                currency=symbol.currency,
                created_at=symbol.created_at,
                updated_at=symbol.updated_at
            ) for symbol in symbols]
        except Exception as e:
            self.log_error("Failed to search symbols", error=e, query=query)
            raise DataServiceException(f"Failed to search symbols: {e}")

    async def update_symbol(self, ticker: str, symbol_data: SymbolUpdate) -> SymbolResponse:
        """Update an existing symbol."""
        try:
            # Get existing symbol
            symbol = await self.symbol_repo.get_by_ticker(ticker)
            if not symbol:
                raise NotFoundError(f"Symbol {ticker} not found")

            # Update fields
            if symbol_data.name is not None:
                symbol.name = symbol_data.name
            if symbol_data.exchange is not None:
                symbol.exchange = symbol_data.exchange
            if symbol_data.currency is not None:
                symbol.currency = symbol_data.currency

            # Save changes
            await self.symbol_repo.update(symbol)

            return SymbolResponse(
                id=str(symbol.id),
                ticker=symbol.ticker,
                name=symbol.name,
                exchange=symbol.exchange,
                currency=symbol.currency,
                created_at=symbol.created_at,
                updated_at=symbol.updated_at
            )
        except NotFoundError:
            raise
        except Exception as e:
            self.log_error("Failed to update symbol", error=e, ticker=ticker)
            raise DataServiceException(f"Failed to update symbol: {e}")

    async def delete_symbol(self, ticker: str) -> bool:
        """Delete a symbol and all related data."""
        try:
            # Get existing symbol
            symbol = await self.symbol_repo.get_by_ticker(ticker)
            if not symbol:
                raise NotFoundError(f"Symbol {ticker} not found")

            # Delete the symbol (cascade will handle related data)
            await self.symbol_repo.delete(symbol.id)

            self.log_info("Symbol deleted successfully", ticker=ticker)
            return True

        except NotFoundError:
            raise
        except Exception as e:
            self.log_error("Failed to delete symbol", error=e, ticker=ticker)
            raise DataServiceException(f"Failed to delete symbol: {e}")

    async def _validate_ticker_with_yahoo(self, ticker: str) -> bool:
        """Validate ticker with Yahoo Finance."""
        try:
            # Use the YahooFinanceService to validate
            ticker_info = await self.yf_service.get_ticker_info(ticker)
            return ticker_info is not None and len(ticker_info) > 0
        except Exception as e:
            self.log_error("Failed to validate ticker with Yahoo", error=e, ticker=ticker)
            return False

    async def get_sectors(self) -> List[str]:
        """Get list of available sectors."""
        try:
            # Since we don't have sector field in Symbol model,
            # return common market sectors
            sectors = [
                "Technology",
                "Healthcare",
                "Financial Services",
                "Consumer Cyclical",
                "Communication Services",
                "Industrials",
                "Consumer Defensive",
                "Energy",
                "Utilities",
                "Real Estate",
                "Materials",
                "Basic Materials",
                "Aerospace & Defense",
                "Automotive",
                "Banking",
                "Biotechnology",
                "Insurance",
                "Oil & Gas",
                "Pharmaceuticals",
                "Retail",
                "Telecommunications"
            ]

            self.log_info("Retrieved sectors list", count=len(sectors))
            return sorted(sectors)

        except Exception as e:
            self.log_error("Failed to get sectors", error=e)
            raise DataServiceException(f"Failed to get sectors: {e}")

    async def get_currencies(self) -> List[str]:
        """Get list of available currencies."""
        try:
            # Return common trading currencies
            currencies = [
                "USD",  # US Dollar
                "EUR",  # Euro
                "GBP",  # British Pound
                "JPY",  # Japanese Yen
                "CAD",  # Canadian Dollar
                "AUD",  # Australian Dollar
                "CHF",  # Swiss Franc
                "CNY",  # Chinese Yuan
                "BRL",  # Brazilian Real
                "MXN",  # Mexican Peso
                "INR",  # Indian Rupee
                "KRW",  # South Korean Won
                "SGD",  # Singapore Dollar
                "HKD",  # Hong Kong Dollar
                "NOK",  # Norwegian Krone
                "SEK",  # Swedish Krona
                "DKK",  # Danish Krone
                "PLN",  # Polish Zloty
                "CZK",  # Czech Koruna
                "HUF"   # Hungarian Forint
            ]

            self.log_info("Retrieved currencies list", count=len(currencies))
            return sorted(currencies)

        except Exception as e:
            self.log_error("Failed to get currencies", error=e)
            raise DataServiceException(f"Failed to get currencies: {e}")


class PriceService(BaseService):
    """Service for price data management."""
    
    def __init__(self, db_session: Optional[AsyncSession] = None):
        super().__init__(db_session)
        self.price_repo = PriceRepository(db_session)
        self.symbol_repo = SymbolRepository(db_session)
        self.yf_service = YahooFinanceService(db_session)
    
    async def sync_price_data(self, request: DataSyncRequest) -> DataSyncResponse:
        """Sync price data from Yahoo Finance."""
        start_time = datetime.utcnow()
        
        try:
            # Get or create symbol
            symbol = await self.symbol_repo.get_by_ticker(request.ticker)
            if not symbol:
                raise NotFoundError(f"Symbol {request.ticker} not found")
            
            # Determine date range
            start_date = request.start_date
            end_date = request.end_date or date.today()
            
            # If no start date provided, get from last available data
            if not start_date:
                latest_date = await self.price_repo.get_latest_price_date(str(symbol.id))
                start_date = latest_date + timedelta(days=1) if latest_date else date(2020, 1, 1)
            
            # Skip if no new data needed
            if start_date > end_date:
                return DataSyncResponse(
                    ticker=request.ticker,
                    records_added=0,
                    records_updated=0,
                    date_range={"start": start_date, "end": end_date},
                    source=request.source,
                    duration_seconds=0.0
                )
            
            # Download data from Yahoo Finance
            df = await self.yf_service.download_price_data(
                request.ticker, start_date, end_date
            )
            
            # Prepare data for database
            price_records = []
            for _, row in df.iterrows():
                price_records.append({
                    'symbol_id': symbol.id,
                    'date': row['date'].date() if hasattr(row['date'], 'date') else row['date'],
                    'open': float(row['open']),
                    'high': float(row['high']),
                    'low': float(row['low']),
                    'close': float(row['close']),
                    'volume': int(row['volume']) if pd.notna(row['volume']) else 0,
                    'created_at': datetime.utcnow(),
                    'updated_at': datetime.utcnow()
                })
            
            # Upsert prices
            records_affected = await self.price_repo.upsert_prices(price_records)
            
            duration = (datetime.utcnow() - start_time).total_seconds()
            
            self.log_info("Price data sync completed", 
                         ticker=request.ticker, 
                         records=records_affected,
                         duration=duration)
            
            return DataSyncResponse(
                ticker=request.ticker,
                records_added=records_affected,  # Simplified - could be split into added/updated
                records_updated=0,
                date_range={"start": start_date, "end": end_date},
                source=request.source,
                duration_seconds=duration
            )
            
        except (NotFoundError, ExternalAPIError):
            raise
        except Exception as e:
            self.log_error("Failed to sync price data", error=e, ticker=request.ticker)
            raise DataServiceException(f"Failed to sync price data: {e}")
    
    async def get_price_data(
        self,
        ticker: str,
        start_date: date,
        end_date: date
    ) -> List[PriceData]:
        """Get price data for a ticker."""
        try:
            symbol = await self.symbol_repo.get_by_ticker(ticker)
            if not symbol:
                raise NotFoundError(f"Symbol {ticker} not found")
            
            prices = await self.price_repo.get_price_range(
                str(symbol.id), start_date, end_date
            )
            
            return [
                PriceData(
                    date=price.date,
                    open=float(price.open),
                    high=float(price.high),
                    low=float(price.low),
                    close=float(price.close),
                    volume=price.volume
                )
                for price in prices
            ]
            
        except NotFoundError:
            raise
        except Exception as e:
            self.log_error("Failed to get price data", error=e, ticker=ticker)
            raise DataServiceException(f"Failed to get price data: {e}")


class IndicatorService(BaseService):
    """Service for technical indicator calculations."""

    def __init__(self, db_session: Optional[AsyncSession] = None):
        super().__init__(db_session)
        self.indicator_repo = IndicatorRepository(db_session)
        self.price_repo = PriceRepository(db_session)
        self.symbol_repo = SymbolRepository(db_session)

    def _calculate_hash(self, params: Dict[str, Any]) -> str:
        """Calculate MD5 hash of parameters."""
        params_str = str(sorted(params.items()))
        return hashlib.md5(params_str.encode()).hexdigest()

    async def calculate_indicators(self, request: DataUpdateRequest) -> Dict[str, int]:
        """Calculate technical indicators for a symbol."""
        try:
            # Get symbol
            symbol = await self.symbol_repo.get_by_ticker(request.ticker)
            if not symbol:
                raise NotFoundError(f"Symbol {request.ticker} not found")

            # Get price data
            start_date = request.start_date or date(2020, 1, 1)
            end_date = request.end_date or date.today()

            prices = await self.price_repo.get_price_range(
                str(symbol.id), start_date, end_date
            )

            if not prices:
                raise DataServiceException(f"No price data found for {request.ticker}")

            # Convert to DataFrame
            df = pd.DataFrame([
                {
                    'date': price.date,
                    'open': float(price.open),
                    'high': float(price.high),
                    'low': float(price.low),
                    'close': float(price.close),
                    'volume': price.volume or 0
                }
                for price in prices
            ])
            df.set_index('date', inplace=True)
            df.sort_index(inplace=True)

            # Calculate indicators
            results = {}
            for indicator_name in request.indicators:
                try:
                    indicator_data = await self._calculate_single_indicator(
                        df, indicator_name, symbol.id, request.recalculate
                    )
                    results[indicator_name] = len(indicator_data)

                    if indicator_data:
                        await self.indicator_repo.upsert_indicators(indicator_data)

                except Exception as e:
                    self.log_error(f"Failed to calculate {indicator_name}",
                                 error=e, ticker=request.ticker)
                    results[indicator_name] = 0

            self.log_info("Indicators calculated",
                         ticker=request.ticker,
                         results=results)

            return results

        except (NotFoundError, DataServiceException):
            raise
        except Exception as e:
            self.log_error("Failed to calculate indicators", error=e, ticker=request.ticker)
            raise DataServiceException(f"Failed to calculate indicators: {e}")

    async def _calculate_single_indicator(
        self,
        df: pd.DataFrame,
        indicator_name: str,
        symbol_id: str,
        recalculate: bool = False
    ) -> List[Dict[str, Any]]:
        """Calculate a single technical indicator."""

        # Parse indicator name and parameters
        parts = indicator_name.split('_')
        base_name = parts[0]
        period = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None

        # Calculate indicator based on type (basic implementations)
        if base_name == 'SMA':
            if not period:
                raise DataServiceException(f"SMA requires period: {indicator_name}")
            series = df['close'].rolling(window=period).mean()
            params = {'period': period}

        elif base_name == 'EMA':
            if not period:
                raise DataServiceException(f"EMA requires period: {indicator_name}")
            series = df['close'].ewm(span=period).mean()
            params = {'period': period}

        elif base_name == 'RSI':
            period = period or 14
            # Basic RSI calculation
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            series = 100 - (100 / (1 + rs))
            params = {'period': period}

        elif base_name == 'ATR':
            period = period or 14
            # Basic ATR calculation
            high_low = df['high'] - df['low']
            high_close = abs(df['high'] - df['close'].shift())
            low_close = abs(df['low'] - df['close'].shift())
            true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            series = true_range.rolling(window=period).mean()
            params = {'period': period}

        elif base_name == 'BB':
            period = period or 20
            sma = df['close'].rolling(window=period).mean()
            std = df['close'].rolling(window=period).std()
            if indicator_name == 'BB_UPPER':
                series = sma + (std * 2)
            elif indicator_name == 'BB_LOWER':
                series = sma - (std * 2)
            else:  # BB_20 (middle band)
                series = sma
            params = {'period': period, 'std': 2.0}

        elif base_name in ['MACD', 'STOCH', 'ADX']:
            # For now, return SMA as placeholder for complex indicators
            period = period or 14
            series = df['close'].rolling(window=period).mean()
            params = {'period': period}
            self.log_warning(f"Using SMA placeholder for {base_name} indicator")

        else:
            raise DataServiceException(f"Unsupported indicator: {indicator_name}")

        # Prepare data for database
        params_hash = self._calculate_hash(params)
        indicator_data = []

        for date, value in series.items():
            if pd.notna(value):
                indicator_data.append({
                    'symbol_id': symbol_id,
                    'date': date,
                    'name': indicator_name,
                    'value': float(value),
                    'params_hash': params_hash,
                    'created_at': datetime.utcnow(),
                    'updated_at': datetime.utcnow()
                })

        return indicator_data

    async def get_indicator_data(
        self,
        ticker: str,
        indicator_name: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[IndicatorData]:
        """Get indicator data for a ticker."""
        try:
            symbol = await self.symbol_repo.get_by_ticker(ticker)
            if not symbol:
                raise NotFoundError(f"Symbol {ticker} not found")

            indicators = await self.indicator_repo.get_indicators(
                str(symbol.id), indicator_name, start_date, end_date
            )

            return [
                IndicatorData(
                    date=indicator.date,
                    name=indicator.name,
                    value=float(indicator.value),
                    params_hash=indicator.params_hash
                )
                for indicator in indicators
            ]

        except NotFoundError:
            raise
        except Exception as e:
            self.log_error("Failed to get indicator data",
                          error=e, ticker=ticker, indicator=indicator_name)
            raise DataServiceException(f"Failed to get indicator data: {e}")
