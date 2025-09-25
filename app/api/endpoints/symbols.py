"""
Symbol management endpoints.
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.services.data_service import SymbolService
from app.schemas.data_schemas import SymbolCreate, SymbolResponse, SymbolUpdate
from app.schemas.base import SuccessResponse

router = APIRouter(prefix="/symbols")

# Helper to open a fresh AsyncSession bound to the current event loop, reusing the
# test DB url if the dependency override provided a session bound to a test engine.
async def _open_session_from_dep(dep_session: AsyncSession):
    from contextlib import asynccontextmanager
    from app.core.database import AsyncSessionLocal

    @asynccontextmanager
    async def _ctx():
        # Always open a fresh session from app's AsyncSessionLocal (engine uses NullPool)
        async with AsyncSessionLocal() as s:
            yield s

    return _ctx()



@router.get("/")
async def list_symbols(
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    size: int = Query(10, ge=1, le=1000, description="Page size"),
    sector: Optional[str] = Query(None, description="Filter by sector"),
    currency: Optional[str] = Query(None, description="Filter by currency"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    _session: AsyncSession = Depends(get_async_session)
):
    """List all symbols with optional filtering. Returns { data: [...], meta: {...} }"""
    async with (await _open_session_from_dep(_session)) as session:
        symbol_service = SymbolService(session)

        filters = {}
        if sector:
            filters['sector'] = sector
        if currency:
            filters['currency'] = currency
        if is_active is not None:
            filters['is_active'] = is_active

        skip = (page - 1) * size
        items = await symbol_service.list_symbols(skip=skip, limit=size, filters=filters)

        # Use repository count for total (based on same DB as session)
        total = await symbol_service.symbol_repo.count(filters)
        return {
            "data": [item.model_dump() for item in items],
            "meta": {"page": page, "size": size, "total": total}
        }


@router.post("/", response_model=SymbolResponse, status_code=201)
async def create_symbol(
    symbol_data: SymbolCreate,
    _session: AsyncSession = Depends(get_async_session)
):
    """Create a new symbol."""
    async with (await _open_session_from_dep(_session)) as session:
        symbol_service = SymbolService(session)
        try:
            symbol = await symbol_service.create_symbol(symbol_data)
            return symbol
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            # Map duplicate errors to 409 Conflict explicitly
            from app.services.base import DuplicateError
            if isinstance(e, DuplicateError):
                raise HTTPException(status_code=409, detail=str(e))
            raise HTTPException(status_code=500, detail=f"Failed to create symbol: {str(e)}")


@router.get("/{ticker}/validate", response_model=dict)
async def validate_symbol(
    ticker: str,
    _session: AsyncSession = Depends(get_async_session)
):
    """Validate a symbol with Yahoo Finance."""
    async with (await _open_session_from_dep(_session)) as session:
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
    _session: AsyncSession = Depends(get_async_session)
):
    """Search symbols by name or ticker."""
    async with (await _open_session_from_dep(_session)) as session:
        symbol_service = SymbolService(session)
        try:
            symbols = await symbol_service.search_symbols(query, limit=limit)
            return symbols
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/sectors", response_model=List[str])
async def list_sectors(
    _session: AsyncSession = Depends(get_async_session)
):
    """Get list of all sectors."""
    async with (await _open_session_from_dep(_session)) as session:
        symbol_service = SymbolService(session)
        try:
            sectors = await symbol_service.get_sectors()
            return sectors
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to get sectors: {str(e)}")


@router.get("/currencies", response_model=List[str])
async def list_currencies(
    _session: AsyncSession = Depends(get_async_session)
):
    """Get list of all currencies."""
    async with (await _open_session_from_dep(_session)) as session:
        symbol_service = SymbolService(session)
        try:
            currencies = await symbol_service.get_currencies()
            return currencies
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to get currencies: {str(e)}")


# --- Dynamic UUID-based endpoints (placed after static routes to avoid path conflicts) ---
@router.get("/{symbol_id}", response_model=SymbolResponse)
async def get_symbol(
    symbol_id: UUID,
    _session: AsyncSession = Depends(get_async_session)
):
    """Get a specific symbol by ID."""
    async with (await _open_session_from_dep(_session)) as session:
        symbol_service = SymbolService(session)
        symbol = await symbol_service.symbol_repo.get_by_id(symbol_id)
        if not symbol:
            raise HTTPException(status_code=404, detail=f"Symbol {symbol_id} not found")
        return symbol_service._to_symbol_response(symbol)


@router.put("/{symbol_id}", response_model=SymbolResponse)
async def update_symbol(
    symbol_id: UUID,
    symbol_data: SymbolUpdate,
    _session: AsyncSession = Depends(get_async_session)
):
    """Update an existing symbol by ID."""
    async with (await _open_session_from_dep(_session)) as session:
        symbol_service = SymbolService(session)

        # Check if symbol exists
        existing_symbol = await symbol_service.symbol_repo.get_by_id(symbol_id)
        if not existing_symbol:
            raise HTTPException(status_code=404, detail=f"Symbol {symbol_id} not found")

        try:
            updated_symbol = await symbol_service.symbol_repo.update(symbol_id, symbol_data)
            return symbol_service._to_symbol_response(updated_symbol)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to update symbol: {str(e)}")


@router.delete("/{symbol_id}", response_model=SuccessResponse)
async def delete_symbol(
    symbol_id: UUID,
    _session: AsyncSession = Depends(get_async_session)
):
    """Delete a symbol by ID."""
    async with (await _open_session_from_dep(_session)) as session:
        symbol_service = SymbolService(session)

        # Check if symbol exists
        existing_symbol = await symbol_service.symbol_repo.get_by_id(symbol_id)
        if not existing_symbol:
            raise HTTPException(status_code=404, detail=f"Symbol {symbol_id} not found")

        try:
            await symbol_service.symbol_repo.delete(symbol_id)
            return SuccessResponse(message=f"Symbol {symbol_id} deleted successfully")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to delete symbol: {str(e)}")
