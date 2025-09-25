"""
Integration test for indicators update flow:
1) create a symbol
2) sync price data (uses demo/yfinance fallback)
3) call indicators update endpoint and assert success
"""
from datetime import date, timedelta

import pytest


@pytest.mark.asyncio
async def test_indicators_update_flow(client):
    """Full flow integration test for indicators update using async `client` fixture."""

    # 1) Create symbol
    symbol_payload = {
        "ticker": "INTSYMB",
        "name": "Integration Symbol",
        "exchange": "TESTEX",
        "currency": "USD",
    }

    resp = await client.post("/api/v1/data/symbols", json=symbol_payload)
    assert resp.status_code == 201
    symbol = resp.json()
    assert symbol["ticker"] == "INTSYMB"

    # 2) Sync price data (use a small date range)
    start = (date.today() - timedelta(days=90)).isoformat()
    end = date.today().isoformat()

    sync_payload = {
        "ticker": "INTSYMB",
        "start_date": start,
        "end_date": end,
        "source": "yahoo_finance",
        "force_update": True
    }

    resp = await client.post("/api/v1/data/prices/sync", json=sync_payload)
    # Accept either 200 or 201 depending on implementation
    assert resp.status_code in (200, 201)

    # 3) Update indicators
    resp = await client.post("/api/v1/data/indicators/update?ticker=INTSYMB")

    # The endpoint should return SuccessResponse (200) if prices were synced
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("success") is True
    assert "message" in data

