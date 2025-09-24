"""
Data API endpoints.
"""
from datetime import datetime, date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.schemas.data_schemas import (
    SymbolCreate, SymbolResponse, DataSyncRequest, DataSyncResponse,
    DataUpdateRequest, PriceDataResponse
)
from app.schemas.base import SuccessResponse
from app.services.data_service import SymbolService, PriceService, IndicatorService
from app.services.base import NotFoundError, DataServiceException
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.post("/symbols", response_model=SymbolResponse, status_code=status.HTTP_201_CREATED)
async def create_symbol(
    symbol_data: SymbolCreate,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Create a new symbol.

    From case requirements:
    POST /data/symbols - Criar símbolo
    """
    try:
        logger.info("Creating symbol", ticker=symbol_data.ticker)

        symbol_service = SymbolService(db)
        symbol = await symbol_service.create_symbol(symbol_data)

        return symbol

    except DataServiceException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Error creating symbol", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to create symbol")


@router.get("/symbols", response_model=List[SymbolResponse])
async def list_symbols(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    search: Optional[str] = Query(None, description="Search symbols by name or ticker"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    List available symbols with search.

    From case requirements:
    GET /data/symbols - Listar símbolos
    """
    try:
        logger.info("Listing symbols", skip=skip, limit=limit, search=search)

        symbol_service = SymbolService(db)

        if search:
            symbols = await symbol_service.search_symbols(search, limit)
        else:
            # For now, return empty list - would implement pagination in repository
            symbols = []

        return symbols

    except Exception as e:
        logger.error("Error listing symbols", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to list symbols")


@router.post("/prices/sync", response_model=DataSyncResponse)
async def sync_price_data(
    sync_request: DataSyncRequest,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Sync price data from external source (Yahoo Finance).

    From case requirements:
    POST /data/prices/sync - Sincronizar preços
    """
    try:
        logger.info("Syncing price data", ticker=sync_request.ticker)

        price_service = PriceService(db)
        result = await price_service.sync_price_data(sync_request)

        return result

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DataServiceException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Error syncing price data", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail=f"Failed to sync price data: {str(e)}")


@router.post("/indicators/calculate", response_model=dict)
async def calculate_indicators(
    update_request: DataUpdateRequest,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Calculate technical indicators for a ticker.

    From case requirements:
    POST /data/indicators/calculate - Calcular indicadores
    """
    try:
        logger.info("Calculating indicators",
                   ticker=update_request.ticker,
                   indicators=update_request.indicators)

        indicator_service = IndicatorService(db)
        results = await indicator_service.calculate_indicators(update_request)

        return {
            "ticker": update_request.ticker,
            "indicators_calculated": results,
            "success": True
        }

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DataServiceException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Error calculating indicators", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to calculate indicators")


@router.post("/indicators/update", response_model=SuccessResponse)
async def update_indicators(
    ticker: str,
    start_date: Optional[date] = Query(None, description="Start date for update"),
    end_date: Optional[date] = Query(None, description="End date for update"),
    recalculate: bool = Query(False, description="Force recalculation"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Force update/calculation of indicators for a ticker.

    From case requirements:
    POST /data/indicators/update - Força atualização/cálculo de indicadores
    """
    try:
        logger.info("Updating indicators", ticker=ticker)

        indicator_service = IndicatorService(db)

        # Default indicators to calculate
        default_indicators = [
            "SMA_10", "SMA_20", "SMA_50", "SMA_200",
            "EMA_12", "EMA_26",
            "RSI_14",
            "ATR_14",
            "BB_20"
        ]

        update_request = DataUpdateRequest(
            ticker=ticker,
            start_date=start_date,
            end_date=end_date,
            indicators=default_indicators,
            recalculate=recalculate
        )

        results = await indicator_service.calculate_indicators(update_request)

        total_calculated = sum(results.values())

        return SuccessResponse(
            success=True,
            message=f"Updated {total_calculated} indicator values for {ticker}",
            data=results
        )

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DataServiceException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Error updating indicators", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to update indicators")


@router.get("/symbols/{symbol}/indicators")
async def get_symbol_indicators(
    symbol: str,
    indicators: List[str] = Query(..., description="List of indicators to calculate"),
    start_date: Optional[datetime] = Query(None, description="Start date for data"),
    end_date: Optional[datetime] = Query(None, description="End date for data"),
    frequency: str = Query("1d", description="Data frequency"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get technical indicators for a symbol.
    """
    logger.info(
        "Getting symbol indicators",
        symbol=symbol,
        indicators=indicators,
        start_date=start_date,
        end_date=end_date,
        frequency=frequency,
    )
    
    # TODO: Implement indicator calculation
    return {"message": f"Get indicators for {symbol} - to be implemented"}


@router.get("/sources")
async def list_data_sources():
    """
    List available data sources.
    """
    logger.info("Listing data sources")
    
    # TODO: Implement data sources listing
    return {
        "sources": [
            {"name": "yahoo_finance", "enabled": True, "description": "Yahoo Finance"},
            {"name": "alpha_vantage", "enabled": False, "description": "Alpha Vantage"},
            {"name": "quandl", "enabled": False, "description": "Quandl"},
            {"name": "fred", "enabled": False, "description": "FRED"},
        ]
    }


@router.post("/sources/{source_name}/sync")
async def sync_data_source(
    source_name: str,
    symbols: Optional[List[str]] = Query(None, description="Symbols to sync"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Sync data from a specific source.
    """
    logger.info("Syncing data source", source_name=source_name, symbols=symbols)
    
    # TODO: Implement data source sync
    return {"message": f"Sync {source_name} - to be implemented"}


@router.get("/quality/{symbol}")
async def get_data_quality(
    symbol: str,
    start_date: Optional[datetime] = Query(None, description="Start date for analysis"),
    end_date: Optional[datetime] = Query(None, description="End date for analysis"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get data quality metrics for a symbol.
    """
    logger.info("Getting data quality", symbol=symbol)
    
    # TODO: Implement data quality analysis
    return {"message": f"Get data quality for {symbol} - to be implemented"}


@router.get("/stats/{symbol}")
async def get_data_stats(
    symbol: str,
    start_date: Optional[datetime] = Query(None, description="Start date for stats"),
    end_date: Optional[datetime] = Query(None, description="End date for stats"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get statistical information about symbol data.
    """
    logger.info("Getting data stats", symbol=symbol)
    
    # TODO: Implement data statistics
    return {"message": f"Get stats for {symbol} - to be implemented"}
