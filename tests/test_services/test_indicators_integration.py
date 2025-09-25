import pytest

from datetime import date, timedelta

from app.services.data_service import SymbolService, PriceService, IndicatorService
from app.schemas.data_schemas import DataSyncRequest, DataUpdateRequest, SymbolCreate


@pytest.mark.asyncio
async def test_indicator_update_service_flow(test_session, mock_yfinance):
    """Service-level integration test: create symbol, sync prices, calculate indicators."""
    # Initialize services with the provided test_session
    symbol_service = SymbolService(test_session)
    price_service = PriceService(test_session)
    indicator_service = IndicatorService(test_session)

    # Create symbol
    symbol_data = SymbolCreate(
        ticker="SRVINT",
        name="Service Integration",
        exchange="TESTEX",
        currency="USD",
    )

    created = await symbol_service.create_symbol(symbol_data)
    assert created.ticker == "SRVINT"

    # Sync prices for last 60 days
    sync_req = DataSyncRequest(
        ticker="SRVINT",
        start_date=date.today() - timedelta(days=60),
        end_date=date.today(),
        source="yahoo_finance",
        force_update=True
    )

    sync_result = await price_service.sync_price_data(sync_req)
    assert sync_result.records_added > 0

    # Calculate indicators
    update_req = DataUpdateRequest(
        ticker="SRVINT",
        indicators=["SMA_20", "RSI_14"],
        start_date=date.today() - timedelta(days=60),
        end_date=date.today(),
        recalculate=True
    )

    results = await indicator_service.calculate_indicators(update_req)
    # At least one indicator should have been calculated
    assert isinstance(results, dict)
    assert results.get("SMA_20", 0) > 0
