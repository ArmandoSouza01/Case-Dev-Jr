"""
API endpoint tests.
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app

client = TestClient(app)


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check(self):
        """Test health check returns 200."""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] == "healthy"


class TestSymbolsEndpoint:
    """Test symbols CRUD endpoints."""
    
    def test_list_symbols(self):
        """Test listing symbols."""
        response = client.get("/api/v1/symbols")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_create_symbol(self):
        """Test creating a new symbol."""
        symbol_data = {
            "ticker": "TEST.SA",
            "name": "Test Company",
            "sector": "Technology",
            "currency": "BRL"
        }
        response = client.post("/api/v1/symbols", json=symbol_data)
        assert response.status_code in [200, 201]
        data = response.json()
        assert data["ticker"] == "TEST.SA"
    
    def test_get_symbol(self):
        """Test getting a specific symbol."""
        # First create a symbol
        symbol_data = {
            "ticker": "GET_TEST.SA",
            "name": "Get Test Company",
            "sector": "Technology",
            "currency": "BRL"
        }
        client.post("/api/v1/symbols", json=symbol_data)
        
        # Then get it
        response = client.get("/api/v1/symbols/GET_TEST.SA")
        assert response.status_code == 200
        data = response.json()
        assert data["ticker"] == "GET_TEST.SA"
    
    def test_update_symbol(self):
        """Test updating a symbol."""
        # First create a symbol
        symbol_data = {
            "ticker": "UPDATE_TEST.SA",
            "name": "Update Test Company",
            "sector": "Technology",
            "currency": "BRL"
        }
        client.post("/api/v1/symbols", json=symbol_data)
        
        # Then update it
        update_data = {
            "name": "Updated Test Company",
            "sector": "Finance",
            "currency": "BRL",
            "is_active": True
        }
        response = client.put("/api/v1/symbols/UPDATE_TEST.SA", json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Test Company"
        assert data["sector"] == "Finance"


class TestDataEndpoints:
    """Test data-related endpoints."""
    
    def test_download_data_validation(self):
        """Test data download with validation."""
        download_data = {
            "ticker": "INVALID_TICKER",
            "start_date": "2023-01-01",
            "end_date": "2023-12-31"
        }
        response = client.post("/api/v1/data/download", json=download_data)
        # Should handle invalid ticker gracefully
        assert response.status_code in [200, 400, 422]
    
    def test_get_prices_empty(self):
        """Test getting prices for non-existent data."""
        response = client.get("/api/v1/data/prices/NONEXISTENT.SA")
        assert response.status_code in [200, 404]
    
    def test_calculate_indicators_validation(self):
        """Test indicator calculation with validation."""
        indicators_data = {
            "ticker": "TEST.SA",
            "indicators": ["SMA_20", "RSI_14"],
            "start_date": "2023-01-01",
            "end_date": "2023-12-31"
        }
        response = client.post("/api/v1/data/indicators", json=indicators_data)
        # Should handle missing price data gracefully
        assert response.status_code in [200, 400, 422]


class TestBacktestEndpoints:
    """Test backtest endpoints."""
    
    def test_create_backtest(self):
        """Test creating a backtest."""
        backtest_data = {
            "name": "Test Backtest",
            "description": "Test strategy",
            "strategy_name": "sma_crossover",
            "symbols": ["TEST.SA"],
            "start_date": "2023-01-01",
            "end_date": "2023-12-31",
            "initial_cash": 100000.0,
            "commission": 0.001,
            "parameters": {
                "fast_period": 10,
                "slow_period": 20
            }
        }
        response = client.post("/api/v1/backtests", json=backtest_data)
        assert response.status_code in [200, 201]
        data = response.json()
        assert "id" in data
        assert data["name"] == "Test Backtest"
    
    def test_list_backtests(self):
        """Test listing backtests."""
        response = client.get("/api/v1/backtests")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestStrategyEndpoints:
    """Test strategy analysis endpoints."""
    
    def test_analyze_strategy(self):
        """Test strategy analysis."""
        analysis_data = {
            "strategy_name": "trend_following",
            "ticker": "TEST.SA",
            "start_date": "2023-01-01",
            "end_date": "2023-12-31",
            "parameters": {
                "atr_period": 14,
                "donchian_period": 20,
                "risk_per_trade": 0.01
            }
        }
        response = client.post("/api/v1/strategies/analyze", json=analysis_data)
        # Should handle missing data gracefully
        assert response.status_code in [200, 400, 422]


class TestMLEndpoints:
    """Test ML prediction endpoints."""
    
    def test_ml_predict_validation(self):
        """Test ML prediction with validation."""
        prediction_data = {
            "ticker": "TEST.SA",
            "model_type": "logistic_regression",
            "features": ["returns", "rsi", "sma_ratio"],
            "prediction_horizon": 1
        }
        response = client.post("/api/v1/ml/predict", json=prediction_data)
        # Should handle missing data gracefully
        assert response.status_code in [200, 400, 422]


class TestJobEndpoints:
    """Test job management endpoints."""
    
    def test_list_jobs(self):
        """Test listing jobs."""
        response = client.get("/api/v1/jobs")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


# Fixtures for test data
@pytest.fixture
def sample_symbol():
    """Create a sample symbol for testing."""
    symbol_data = {
        "ticker": "FIXTURE.SA",
        "name": "Fixture Company",
        "sector": "Technology",
        "currency": "BRL"
    }
    response = client.post("/api/v1/symbols", json=symbol_data)
    return response.json()


@pytest.fixture
def sample_backtest(sample_symbol):
    """Create a sample backtest for testing."""
    backtest_data = {
        "name": "Fixture Backtest",
        "description": "Test backtest",
        "strategy_name": "sma_crossover",
        "symbols": [sample_symbol["ticker"]],
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "initial_cash": 100000.0,
        "commission": 0.001,
        "parameters": {
            "fast_period": 10,
            "slow_period": 20
        }
    }
    response = client.post("/api/v1/backtests", json=backtest_data)
    return response.json()


class TestIntegration:
    """Integration tests using fixtures."""

    def test_full_workflow(self, sample_symbol, sample_backtest):
        """Test complete workflow from symbol to backtest."""
        # Verify symbol was created
        assert sample_symbol["ticker"] == "FIXTURE.SA"

        # Verify backtest was created
        assert sample_backtest["name"] == "Fixture Backtest"

        # Get backtest results
        backtest_id = sample_backtest["id"]
        response = client.get(f"/api/v1/backtests/{backtest_id}/results")
        assert response.status_code in [200, 404]  # 404 if no results yet


class TestMockedEndpoints:
    """Test endpoints with mocked services."""

    @patch('app.services.data_service.SymbolService.list_symbols')
    def test_list_symbols_mocked(self, mock_list):
        """Test list symbols with mocked service."""
        mock_list.return_value = [
            {
                "id": 1,
                "ticker": "AAPL",
                "name": "Apple Inc.",
                "sector": "Technology",
                "currency": "USD",
                "is_active": True
            }
        ]

        response = client.get("/api/v1/symbols/")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["ticker"] == "AAPL"

    @patch('app.services.data_service.YahooFinanceService.validate_ticker')
    def test_download_data_mocked(self, mock_validate):
        """Test download data with mocked validation."""
        mock_validate.return_value = True

        request_data = {
            "ticker": "AAPL",
            "start_date": "2023-01-01",
            "end_date": "2023-12-31"
        }

        response = client.post("/api/v1/data/download", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert "message" in data

    @patch('app.services.ml_service.MLService.predict_direction')
    def test_ml_predict_mocked(self, mock_predict):
        """Test ML prediction with mocked service."""
        mock_predict.return_value = {
            "ticker": "AAPL",
            "prediction": "up",
            "confidence": 0.75,
            "should_trade": True,
            "features_used": ["returns", "rsi"],
            "model_type": "logistic_regression"
        }

        response = client.post("/api/v1/ml/predict?ticker=AAPL")
        assert response.status_code == 200
        data = response.json()
        assert data["ticker"] == "AAPL"
        assert data["prediction"] == "up"
        assert data["confidence"] == 0.75

    def test_get_available_strategies(self):
        """Test get available strategies endpoint."""
        response = client.get("/api/v1/strategies/available")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert "name" in data[0]
        assert "description" in data[0]
        assert "parameters" in data[0]

    def test_get_available_models(self):
        """Test get available ML models endpoint."""
        response = client.get("/api/v1/ml/models/available")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert "name" in data[0]
        assert "description" in data[0]
        assert "type" in data[0]

    def test_get_available_features(self):
        """Test get available ML features endpoint."""
        response = client.get("/api/v1/ml/features/available")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert "name" in data[0]
        assert "description" in data[0]
        assert "type" in data[0]

    def test_get_available_indicators(self):
        """Test get available indicators endpoint."""
        response = client.get("/api/v1/data/indicators/available")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert isinstance(data, list)
        assert "SMA_20" in data
        assert "RSI_14" in data

    def test_get_job_types(self):
        """Test get available job types endpoint."""
        response = client.get("/api/v1/jobs/types/available")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert "data_download" in data
        assert "backtest_execution" in data

    def test_get_job_statuses(self):
        """Test get available job statuses endpoint."""
        response = client.get("/api/v1/jobs/status/available")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert "pending" in data
        assert "running" in data
        assert "completed" in data
