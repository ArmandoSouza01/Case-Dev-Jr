"""
Tests for API endpoints.
"""
import pytest
from fastapi.testclient import TestClient
from datetime import datetime
import json

from app.main import app
from app.core.database import get_async_session
from app.models.data_models import Symbol
from app.models.backtest_models import Backtest, StrategyType, BacktestStatus


@pytest.fixture
def test_client(override_get_session):
    """Create test client with database dependency override."""
    app.dependency_overrides[get_async_session] = override_get_session
    yield TestClient(app)
    app.dependency_overrides.clear()


class TestHealthEndpoint:
    """Test health check endpoint."""

    def test_health_check(self, test_client):
        """Test health check endpoint returns 200."""
        response = test_client.get("/health")
        assert response.status_code == 200

        data = response.json()
        assert "status" in data
        assert data["status"] == "healthy"


class TestSymbolEndpoints:
    """Test symbol-related API endpoints."""

    def test_get_symbols_empty(self, test_client):
        """Test getting symbols when database is empty."""
        response = test_client.get("/api/v1/symbols/")
        assert response.status_code == 200

        data = response.json()
        assert "data" in data
        assert "meta" in data
        assert isinstance(data["data"], list)
        assert data["meta"]["total"] == 0

    def test_create_symbol(self, test_client):
        """Test creating a new symbol."""
        symbol_data = {
            "ticker": "AAPL",
            "name": "Apple Inc.",
            "exchange": "NASDAQ",
            "currency": "USD"
        }

        response = test_client.post("/api/v1/symbols/", json=symbol_data)
        assert response.status_code == 201

        data = response.json()
        assert data["ticker"] == "AAPL"
        assert data["name"] == "Apple Inc."
        assert "id" in data

    def test_create_symbol_duplicate_ticker(self, test_client):
        """Test creating symbol with duplicate ticker."""
        symbol_data = {
            "ticker": "DUPLICATE",
            "name": "First Company",
            "exchange": "NYSE",
            "currency": "USD"
        }

        # Create first symbol
        response1 = test_client.post("/api/v1/symbols/", json=symbol_data)
        assert response1.status_code == 201

        # Try to create duplicate
        symbol_data["name"] = "Second Company"
        response2 = test_client.post("/api/v1/symbols/", json=symbol_data)

        # Should either succeed (if no unique constraint) or fail
        # Behavior depends on database constraints implementation
        assert response2.status_code in [201, 400, 409]

    def test_get_symbols_with_data(self, test_client):
        """Test getting symbols with data."""
        # Create test symbols
        symbols_data = [
            {"ticker": "AAPL", "name": "Apple Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "GOOGL", "name": "Alphabet Inc.", "exchange": "NASDAQ", "currency": "USD"},
            {"ticker": "MSFT", "name": "Microsoft Corp.", "exchange": "NASDAQ", "currency": "USD"},
        ]

        for symbol_data in symbols_data:
            response = test_client.post("/api/v1/symbols/", json=symbol_data)
            assert response.status_code == 201

        # Get symbols
        response = test_client.get("/api/v1/symbols/")
        assert response.status_code == 200

        data = response.json()
        assert len(data["data"]) >= 3
        assert data["meta"]["total"] >= 3

    def test_get_symbol_by_id(self, test_client):
        """Test getting symbol by ID."""
        # Create symbol
        symbol_data = {
            "ticker": "GETTEST",
            "name": "Get Test Corp",
            "exchange": "NYSE",
            "currency": "USD"
        }

        create_response = test_client.post("/api/v1/symbols/", json=symbol_data)
        assert create_response.status_code == 201

        created_symbol = create_response.json()
        symbol_id = created_symbol["id"]

        # Get by ID
        response = test_client.get(f"/api/v1/symbols/{symbol_id}")
        assert response.status_code == 200

        data = response.json()
        assert data["id"] == symbol_id
        assert data["ticker"] == "GETTEST"

    def test_get_symbol_by_id_not_found(self, test_client):
        """Test getting non-existent symbol by ID."""
        from uuid import uuid4

        fake_id = str(uuid4())
        response = test_client.get(f"/api/v1/symbols/{fake_id}")
        assert response.status_code == 404

    def test_update_symbol(self, test_client):
        """Test updating symbol."""
        # Create symbol
        symbol_data = {
            "ticker": "UPDATE",
            "name": "Update Test Corp",
            "exchange": "NYSE",
            "currency": "USD"
        }

        create_response = test_client.post("/api/v1/symbols/", json=symbol_data)
        assert create_response.status_code == 201

        created_symbol = create_response.json()
        symbol_id = created_symbol["id"]

        # Update symbol
        update_data = {"name": "Updated Test Corp"}
        response = test_client.put(f"/api/v1/symbols/{symbol_id}", json=update_data)
        assert response.status_code == 200

        data = response.json()
        assert data["name"] == "Updated Test Corp"
        assert data["ticker"] == "UPDATE"  # Should remain unchanged

    def test_delete_symbol(self, test_client):
        """Test soft deleting symbol."""
        # Create symbol
        symbol_data = {
            "ticker": "DELETE",
            "name": "Delete Test Corp",
            "exchange": "NYSE",
            "currency": "USD"
        }

        create_response = test_client.post("/api/v1/symbols/", json=symbol_data)
        assert create_response.status_code == 201

        created_symbol = create_response.json()
        symbol_id = created_symbol["id"]

        # Delete symbol
        response = test_client.delete(f"/api/v1/symbols/{symbol_id}")
        assert response.status_code in [200, 204]

    def test_get_symbols_pagination(self, test_client):
        """Test symbols pagination."""
        # Create multiple symbols
        for i in range(15):
            symbol_data = {
                "ticker": f"PAGE{i:02d}",
                "name": f"Page Test {i}",
                "exchange": "NYSE",
                "currency": "USD"
            }
            response = test_client.post("/api/v1/symbols/", json=symbol_data)
            assert response.status_code == 201

        # Test first page
        response = test_client.get("/api/v1/symbols/?page=1&size=10")
        assert response.status_code == 200

        data = response.json()
        assert len(data["data"]) <= 10
        assert data["meta"]["page"] == 1
        assert data["meta"]["size"] == 10
        assert data["meta"]["total"] >= 15

    def test_get_available_currencies(self, test_client):
        """Test getting available currencies."""
        # Create symbols with different currencies
        symbols_data = [
            {"ticker": "US", "name": "US Corp", "exchange": "NYSE", "currency": "USD"},
            {"ticker": "BR", "name": "BR Corp", "exchange": "B3", "currency": "BRL"},
            {"ticker": "EU", "name": "EU Corp", "exchange": "EURONEXT", "currency": "EUR"},
        ]

        for symbol_data in symbols_data:
            response = test_client.post("/api/v1/symbols/", json=symbol_data)
            assert response.status_code == 201

        # Get currencies
        response = test_client.get("/api/v1/symbols/currencies")
        assert response.status_code == 200

        currencies = response.json()
        assert isinstance(currencies, list)
        assert "USD" in currencies
        assert "BRL" in currencies
        assert "EUR" in currencies

    def test_get_available_sectors(self, test_client):
        """Test getting available sectors."""
        response = test_client.get("/api/v1/symbols/sectors")
        assert response.status_code == 200

        sectors = response.json()
        assert isinstance(sectors, list)


class TestBacktestEndpoints:
    """Test backtest-related API endpoints."""

    def test_get_backtests_empty(self, test_client):
        """Test getting backtests when database is empty."""
        response = test_client.get("/api/v1/backtests/")
        assert response.status_code == 200

        data = response.json()
        assert "data" in data
        assert "meta" in data
        assert isinstance(data["data"], list)

    def test_create_backtest(self, test_client):
        """Test creating a new backtest."""
        backtest_data = {
            "ticker": "AAPL",
            "start_date": "2024-01-01T00:00:00",
            "end_date": "2024-06-30T23:59:59",
            "strategy_type": "trend_following",
            "strategy_params": {"fast": 10, "slow": 30},
            "initial_cash": 100000.0,
            "commission": 0.001
        }

        response = test_client.post("/api/v1/backtests/", json=backtest_data)
        assert response.status_code == 201

        data = response.json()
        assert data["ticker"] == "AAPL"
        assert data["strategy_type"] == "trend_following"
        assert data["status"] == "pending"
        assert "id" in data

    def test_create_backtest_invalid_data(self, test_client):
        """Test creating backtest with invalid data."""
        invalid_data = {
            "ticker": "",  # Empty ticker
            "start_date": "invalid-date",
            "end_date": "2024-06-30T23:59:59",
            "strategy_type": "invalid_strategy",
            "initial_cash": -1000  # Negative cash
        }

        response = test_client.post("/api/v1/backtests/", json=invalid_data)
        assert response.status_code == 422  # Validation error

    def test_get_backtest_by_id(self, test_client):
        """Test getting backtest by ID."""
        # Create backtest
        backtest_data = {
            "ticker": "GETBT",
            "start_date": "2024-01-01T00:00:00",
            "end_date": "2024-03-31T23:59:59",
            "strategy_type": "mean_reversion",
            "strategy_params": {"period": 20, "std_dev": 2},
            "initial_cash": 50000.0,
            "commission": 0.002
        }

        create_response = test_client.post("/api/v1/backtests/", json=backtest_data)
        assert create_response.status_code == 201

        created_backtest = create_response.json()
        backtest_id = created_backtest["id"]

        # Get by ID
        response = test_client.get(f"/api/v1/backtests/{backtest_id}")
        assert response.status_code == 200

        data = response.json()
        assert data["id"] == backtest_id
        assert data["ticker"] == "GETBT"

    def test_get_backtest_by_id_not_found(self, test_client):
        """Test getting non-existent backtest by ID."""
        from uuid import uuid4

        fake_id = str(uuid4())
        response = test_client.get(f"/api/v1/backtests/{fake_id}")
        assert response.status_code == 404

    def test_update_backtest(self, test_client):
        """Test updating backtest."""
        # Create backtest
        backtest_data = {
            "ticker": "UPDATEBT",
            "start_date": "2024-01-01T00:00:00",
            "end_date": "2024-03-31T23:59:59",
            "strategy_type": "sma_cross",
            "strategy_params": {"fast": 10, "slow": 20},
            "initial_cash": 75000.0,
            "commission": 0.001
        }

        create_response = test_client.post("/api/v1/backtests/", json=backtest_data)
        assert create_response.status_code == 201

        created_backtest = create_response.json()
        backtest_id = created_backtest["id"]

        # Update backtest
        update_data = {"initial_cash": 80000.0}
        response = test_client.put(f"/api/v1/backtests/{backtest_id}", json=update_data)
        assert response.status_code == 200

        data = response.json()
        assert data["initial_cash"] == 80000.0
        assert data["ticker"] == "UPDATEBT"  # Should remain unchanged

    def test_delete_backtest(self, test_client):
        """Test soft deleting backtest."""
        # Create backtest
        backtest_data = {
            "ticker": "DELETEBT",
            "start_date": "2024-01-01T00:00:00",
            "end_date": "2024-03-31T23:59:59",
            "strategy_type": "donchian_breakout",
            "strategy_params": {"period": 20},
            "initial_cash": 60000.0,
            "commission": 0.001
        }

        create_response = test_client.post("/api/v1/backtests/", json=backtest_data)
        assert create_response.status_code == 201

        created_backtest = create_response.json()
        backtest_id = created_backtest["id"]

        # Delete backtest
        response = test_client.delete(f"/api/v1/backtests/{backtest_id}")
        assert response.status_code in [200, 204]

    def test_run_backtest(self, test_client):
        """Test running a backtest."""
        # Create backtest
        backtest_data = {
            "ticker": "RUNBT",
            "start_date": "2024-01-01T00:00:00",
            "end_date": "2024-01-31T23:59:59",
            "strategy_type": "momentum",
            "strategy_params": {"lookback": 14, "threshold": 0.02},
            "initial_cash": 100000.0,
            "commission": 0.001
        }

        create_response = test_client.post("/api/v1/backtests/", json=backtest_data)
        assert create_response.status_code == 201

        created_backtest = create_response.json()
        backtest_id = created_backtest["id"]

        # Run backtest
        response = test_client.post(f"/api/v1/backtests/{backtest_id}/run")

        # Could return 200 (started), 202 (accepted), or error depending on implementation
        assert response.status_code in [200, 202, 400]

    def test_get_backtest_results(self, test_client):
        """Test getting backtest results."""
        # Create and potentially run a backtest
        backtest_data = {
            "ticker": "RESULTS",
            "start_date": "2024-01-01T00:00:00",
            "end_date": "2024-01-31T23:59:59",
            "strategy_type": "trend_following",
            "strategy_params": {"fast": 5, "slow": 15},
            "initial_cash": 50000.0,
            "commission": 0.001
        }

        create_response = test_client.post("/api/v1/backtests/", json=backtest_data)
        assert create_response.status_code == 201

        created_backtest = create_response.json()
        backtest_id = created_backtest["id"]

        # Get results (may be empty if not run yet)
        response = test_client.get(f"/api/v1/backtests/{backtest_id}/results")

        # Should return backtest data even if no results yet
        assert response.status_code in [200, 400]

    def test_get_backtests_pagination(self, test_client):
        """Test backtests pagination."""
        # Create multiple backtests
        for i in range(8):
            backtest_data = {
                "ticker": f"PAGE{i:02d}",
                "start_date": "2024-01-01T00:00:00",
                "end_date": "2024-01-31T23:59:59",
                "strategy_type": "trend_following",
                "strategy_params": {"fast": 10, "slow": 20},
                "initial_cash": 100000.0,
                "commission": 0.001
            }
            response = test_client.post("/api/v1/backtests/", json=backtest_data)
            assert response.status_code == 201

        # Test first page
        response = test_client.get("/api/v1/backtests/?page=1&size=5")
        assert response.status_code == 200

        data = response.json()
        assert len(data["data"]) <= 5
        assert data["meta"]["page"] == 1
        assert data["meta"]["size"] == 5

    def test_get_backtests_filtering(self, test_client):
        """Test backtests filtering by status."""
        # Create backtests with different statuses
        backtests_data = [
            {
                "ticker": "FILTER1",
                "start_date": "2024-01-01T00:00:00",
                "end_date": "2024-01-31T23:59:59",
                "strategy_type": "trend_following",
                "initial_cash": 100000.0,
                "commission": 0.001
            },
            {
                "ticker": "FILTER2",
                "start_date": "2024-02-01T00:00:00",
                "end_date": "2024-02-28T23:59:59",
                "strategy_type": "mean_reversion",
                "initial_cash": 50000.0,
                "commission": 0.002
            }
        ]

        for backtest_data in backtests_data:
            response = test_client.post("/api/v1/backtests/", json=backtest_data)
            assert response.status_code == 201

        # Filter by status
        response = test_client.get("/api/v1/backtests/?status=pending")
        assert response.status_code == 200

        data = response.json()
        # All created backtests should be pending
        assert all(bt["status"] == "pending" for bt in data["data"])


class TestErrorHandling:
    """Test API error handling."""

    def test_invalid_uuid_format(self, test_client):
        """Test API response to invalid UUID format."""
        response = test_client.get("/api/v1/symbols/invalid-uuid")
        assert response.status_code == 422

    def test_missing_required_fields(self, test_client):
        """Test API response to missing required fields."""
        incomplete_data = {"ticker": "INCOMPLETE"}  # Missing required fields

        response = test_client.post("/api/v1/symbols/", json=incomplete_data)
        assert response.status_code == 422

    def test_invalid_json(self, test_client):
        """Test API response to invalid JSON."""
        response = test_client.post(
            "/api/v1/symbols/",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422

    def test_method_not_allowed(self, test_client):
        """Test API response to method not allowed."""
        response = test_client.patch("/api/v1/symbols/")  # PATCH not supported
        assert response.status_code == 405


class TestApiDocumentation:
    """Test API documentation endpoints."""

    def test_openapi_schema(self, test_client):
        """Test OpenAPI schema is accessible."""
        response = test_client.get("/openapi.json")
        assert response.status_code == 200

        schema = response.json()
        assert "openapi" in schema
        assert "paths" in schema

    def test_swagger_docs(self, test_client):
        """Test Swagger documentation is accessible."""
        response = test_client.get("/docs")
        assert response.status_code == 200

    def test_redoc_docs(self, test_client):
        """Test ReDoc documentation is accessible."""
        response = test_client.get("/redoc")
        assert response.status_code == 200