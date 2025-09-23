"""
Symbol management endpoints.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.services.data_service import SymbolService
from app.schemas.data_schemas import SymbolCreate, SymbolUpdate, SymbolResponse
from app.schemas.base import MessageResponse

router = APIRouter(prefix="/symbols", tags=["symbols"])


@router.get("/", response_model=List[SymbolResponse])
async def list_symbols(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    sector: Optional[str] = Query(None, description="Filter by sector"),
    currency: Optional[str] = Query(None, description="Filter by currency"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    session: AsyncSession = Depends(get_async_session)
):
    """List all symbols with optional filtering."""
    symbol_service = SymbolService(session)
    
    filters = {}
    if sector:
        filters['sector'] = sector
    if currency:
        filters['currency'] = currency
    if is_active is not None:
        filters['is_active'] = is_active
    
    symbols = await symbol_service.list_symbols(
        skip=skip, 
        limit=limit, 
        filters=filters
    )
    return symbols


@router.get("/{ticker}", response_model=SymbolResponse)
async def get_symbol(
    ticker: str,
    session: AsyncSession = Depends(get_async_session)
):
    """Get a specific symbol by ticker."""
    symbol_service = SymbolService(session)
    
    symbol = await symbol_service.get_symbol_by_ticker(ticker)
    if not symbol:
        raise HTTPException(status_code=404, detail=f"Symbol {ticker} not found")
    
    return symbol


@router.post("/", response_model=SymbolResponse, status_code=201)
async def create_symbol(
    symbol_data: SymbolCreate,
    session: AsyncSession = Depends(get_async_session)
):
    """Create a new symbol."""
    symbol_service = SymbolService(session)
    
    try:
        symbol = await symbol_service.create_symbol(symbol_data.model_dump())
        return symbol
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create symbol: {str(e)}")


@router.put("/{ticker}", response_model=SymbolResponse)
async def update_symbol(
    ticker: str,
    symbol_data: SymbolUpdate,
    session: AsyncSession = Depends(get_async_session)
):
    """Update an existing symbol."""
    symbol_service = SymbolService(session)
    
    # Check if symbol exists
    existing_symbol = await symbol_service.get_symbol_by_ticker(ticker)
    if not existing_symbol:
        raise HTTPException(status_code=404, detail=f"Symbol {ticker} not found")
    
    try:
        updated_symbol = await symbol_service.update_symbol(ticker, symbol_data.model_dump(exclude_unset=True))
        return updated_symbol
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update symbol: {str(e)}")


@router.delete("/{ticker}", response_model=MessageResponse)
async def delete_symbol(
    ticker: str,
    session: AsyncSession = Depends(get_async_session)
):
    """Delete a symbol."""
    symbol_service = SymbolService(session)
    
    # Check if symbol exists
    existing_symbol = await symbol_service.get_symbol_by_ticker(ticker)
    if not existing_symbol:
        raise HTTPException(status_code=404, detail=f"Symbol {ticker} not found")
    
    try:
        await symbol_service.delete_symbol(ticker)
        return MessageResponse(message=f"Symbol {ticker} deleted successfully")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete symbol: {str(e)}")


@router.get("/{ticker}/validate", response_model=dict)
async def validate_symbol(
    ticker: str,
    session: AsyncSession = Depends(get_async_session)
):
    """Validate a symbol with Yahoo Finance."""
    symbol_service = SymbolService(session)
    
    try:
        is_valid = await symbol_service._validate_ticker_with_yahoo(ticker)
        return {
            "ticker": ticker,
            "is_valid": is_valid,
            "message": "Valid ticker" if is_valid else "Invalid ticker"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")


@router.get("/search/{query}", response_model=List[SymbolResponse])
async def search_symbols(
    query: str,
    limit: int = Query(20, ge=1, le=100, description="Number of results to return"),
    session: AsyncSession = Depends(get_async_session)
):
    """Search symbols by name or ticker."""
    symbol_service = SymbolService(session)
    
    try:
        symbols = await symbol_service.search_symbols(query, limit=limit)
        return symbols
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/sectors/list", response_model=List[str])
async def list_sectors(
    session: AsyncSession = Depends(get_async_session)
):
    """Get list of all sectors."""
    symbol_service = SymbolService(session)
    
    try:
        sectors = await symbol_service.get_sectors()
        return sectors
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get sectors: {str(e)}")


@router.get("/currencies/list", response_model=List[str])
async def list_currencies(
    session: AsyncSession = Depends(get_async_session)
):
    """Get list of all currencies."""
    symbol_service = SymbolService(session)
    
    try:
        currencies = await symbol_service.get_currencies()
        return currencies
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get currencies: {str(e)}")
