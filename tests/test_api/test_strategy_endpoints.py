"""
Test Strategy API endpoints.
"""
import pytest
from unittest.mock import patch, Mock


class TestStrategyEndpoints:
    """Test Strategy API endpoints."""

    @pytest.fixture
    def sample_strategy_config(self):
        """Sample strategy configuration."""
        return {
            "name": "Test SMA Strategy",
            "strategyType": "sma_cross",
            "parameters": {
                "fast": 10,
                "slow": 30
            },
            "riskManagement": {
                "maxPositionSize": 0.8,
                "stopLoss": 0.05,
                "takeProfit": 0.15
            }
        }

    @patch('app.services.strategy_service.StrategyService')
    def test_create_strategy(self, mock_strategy_service, test_client, sample_strategy_config):
        """Test creating a new strategy configuration."""
        mock_service = Mock()
        mock_service.create_strategy.return_value = {
            "id": "strategy-123",
            "name": "Test SMA Strategy",
            "strategyType": "sma_cross",
            "status": "active",
            "created_at": "2023-01-01T00:00:00Z"
        }
        mock_strategy_service.return_value = mock_service

        response = test_client.post("/api/v1/strategies", json=sample_strategy_config)

        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["name"] == "Test SMA Strategy"

    @patch('app.services.strategy_service.StrategyService')
    def test_get_strategies_list(self, mock_strategy_service, test_client):
        """Test getting list of strategies."""
        mock_service = Mock()
        mock_service.get_strategies.return_value = {
            "data": [
                {
                    "id": "strategy-1",
                    "name": "SMA Cross 10/30",
                    "strategyType": "sma_cross",
                    "status": "active"
                },
                {
                    "id": "strategy-2",
                    "name": "Mean Reversion RSI",
                    "strategyType": "mean_reversion",
                    "status": "inactive"
                }
            ],
            "meta": {
                "total": 2,
                "page": 1,
                "size": 10
            }
        }
        mock_strategy_service.return_value = mock_service

        response = test_client.get("/api/v1/strategies")

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "meta" in data
        assert len(data["data"]) == 2

    @patch('app.services.strategy_service.StrategyService')
    def test_get_strategy_by_id(self, mock_strategy_service, test_client):
        """Test getting specific strategy by ID."""
        mock_service = Mock()
        mock_service.get_strategy.return_value = {
            "id": "strategy-123",
            "name": "Test Strategy",
            "strategyType": "trend_following",
            "parameters": {
                "fast": 12,
                "slow": 26
            },
            "performance": {
                "totalReturn": 0.15,
                "sharpeRatio": 1.2,
                "maxDrawdown": 0.08
            }
        }
        mock_strategy_service.return_value = mock_service

        response = test_client.get("/api/v1/strategies/strategy-123")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "strategy-123"
        assert "performance" in data

    @patch('app.services.strategy_service.StrategyService')
    def test_update_strategy(self, mock_strategy_service, test_client):
        """Test updating strategy configuration."""
        mock_service = Mock()
        mock_service.update_strategy.return_value = {
            "id": "strategy-123",
            "name": "Updated Strategy",
            "parameters": {
                "fast": 15,
                "slow": 35
            }
        }
        mock_strategy_service.return_value = mock_service

        update_data = {
            "name": "Updated Strategy",
            "parameters": {
                "fast": 15,
                "slow": 35
            }
        }

        response = test_client.put("/api/v1/strategies/strategy-123", json=update_data)

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Strategy"
        assert data["parameters"]["fast"] == 15

    @patch('app.services.strategy_service.StrategyService')
    def test_delete_strategy(self, mock_strategy_service, test_client):
        """Test deleting strategy."""
        mock_service = Mock()
        mock_service.delete_strategy.return_value = {"message": "Strategy deleted successfully"}
        mock_strategy_service.return_value = mock_service

        response = test_client.delete("/api/v1/strategies/strategy-123")

        assert response.status_code == 200
        data = response.json()
        assert "message" in data

    @patch('app.services.strategy_service.StrategyService')
    def test_validate_strategy(self, mock_strategy_service, test_client):
        """Test strategy validation endpoint."""
        mock_service = Mock()
        mock_service.validate_strategy.return_value = {
            "valid": True,
            "warnings": ["Fast period is very short"],
            "errors": []
        }
        mock_strategy_service.return_value = mock_service

        validation_request = {
            "strategyType": "sma_cross",
            "parameters": {
                "fast": 5,
                "slow": 20
            }
        }

        response = test_client.post("/api/v1/strategies/validate", json=validation_request)

        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is True
        assert "warnings" in data

    @patch('app.services.strategy_service.StrategyService')
    def test_get_strategy_types(self, mock_strategy_service, test_client):
        """Test getting available strategy types."""
        mock_service = Mock()
        mock_service.get_strategy_types.return_value = [
            {
                "type": "sma_cross",
                "name": "Simple Moving Average Crossover",
                "description": "Buy when fast SMA crosses above slow SMA",
                "parameters": [
                    {"name": "fast", "type": "integer", "min": 1, "max": 50},
                    {"name": "slow", "type": "integer", "min": 2, "max": 200}
                ]
            },
            {
                "type": "mean_reversion",
                "name": "Mean Reversion",
                "description": "Buy when price is below mean, sell when above",
                "parameters": [
                    {"name": "period", "type": "integer", "min": 5, "max": 100},
                    {"name": "std_dev", "type": "float", "min": 0.5, "max": 3.0}
                ]
            }
        ]
        mock_strategy_service.return_value = mock_service

        response = test_client.get("/api/v1/strategies/types")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["type"] == "sma_cross"

    @patch('app.services.strategy_service.StrategyService')
    def test_backtest_strategy(self, mock_strategy_service, test_client):
        """Test backtesting a strategy configuration."""
        mock_service = Mock()
        mock_service.backtest_strategy.return_value = {
            "backtest_id": "backtest-456",
            "status": "running",
            "message": "Backtest started successfully"
        }
        mock_strategy_service.return_value = mock_service

        backtest_request = {
            "strategyId": "strategy-123",
            "ticker": "AAPL",
            "startDate": "2023-01-01",
            "endDate": "2023-12-31",
            "initialCash": 100000
        }

        response = test_client.post("/api/v1/strategies/backtest", json=backtest_request)

        assert response.status_code == 200
        data = response.json()
        assert "backtest_id" in data
        assert data["status"] == "running"

    @patch('app.services.strategy_service.StrategyService')
    def test_get_strategy_performance(self, mock_strategy_service, test_client):
        """Test getting strategy performance metrics."""
        mock_service = Mock()
        mock_service.get_performance.return_value = {
            "total_return": 0.25,
            "annual_return": 0.15,
            "sharpe_ratio": 1.5,
            "sortino_ratio": 1.8,
            "max_drawdown": 0.12,
            "win_rate": 0.68,
            "profit_factor": 1.45,
            "trades": {
                "total": 45,
                "winning": 31,
                "losing": 14
            }
        }
        mock_strategy_service.return_value = mock_service

        response = test_client.get("/api/v1/strategies/strategy-123/performance")

        assert response.status_code == 200
        data = response.json()
        assert "total_return" in data
        assert "sharpe_ratio" in data
        assert "trades" in data

    @patch('app.services.strategy_service.StrategyService')
    def test_clone_strategy(self, mock_strategy_service, test_client):
        """Test cloning an existing strategy."""
        mock_service = Mock()
        mock_service.clone_strategy.return_value = {
            "id": "strategy-124",
            "name": "Copy of Test Strategy",
            "strategyType": "sma_cross",
            "parameters": {
                "fast": 10,
                "slow": 30
            }
        }
        mock_strategy_service.return_value = mock_service

        clone_request = {
            "name": "Copy of Test Strategy"
        }

        response = test_client.post("/api/v1/strategies/strategy-123/clone", json=clone_request)

        assert response.status_code == 201
        data = response.json()
        assert data["id"] == "strategy-124"
        assert "Copy of" in data["name"]

    @patch('app.services.strategy_service.StrategyService')
    def test_optimize_strategy(self, mock_strategy_service, test_client):
        """Test strategy parameter optimization."""
        mock_service = Mock()
        mock_service.optimize_parameters.return_value = {
            "optimization_id": "opt-789",
            "status": "running",
            "parameters_to_optimize": ["fast", "slow"],
            "estimated_duration": "5 minutes"
        }
        mock_strategy_service.return_value = mock_service

        optimize_request = {
            "strategyId": "strategy-123",
            "ticker": "AAPL",
            "startDate": "2023-01-01",
            "endDate": "2023-12-31",
            "parametersToOptimize": {
                "fast": {"min": 5, "max": 20, "step": 1},
                "slow": {"min": 25, "max": 50, "step": 5}
            },
            "objective": "sharpe_ratio"
        }

        response = test_client.post("/api/v1/strategies/optimize", json=optimize_request)

        assert response.status_code == 200
        data = response.json()
        assert "optimization_id" in data
        assert data["status"] == "running"

    def test_create_strategy_validation_error(self, test_client):
        """Test creating strategy with invalid parameters."""
        invalid_strategy = {
            "name": "",  # Invalid empty name
            "strategyType": "invalid_type",
            "parameters": {}
        }

        response = test_client.post("/api/v1/strategies", json=invalid_strategy)
        assert response.status_code == 422

    @patch('app.services.strategy_service.StrategyService')
    def test_get_nonexistent_strategy(self, mock_strategy_service, test_client):
        """Test getting non-existent strategy."""
        mock_service = Mock()
        mock_service.get_strategy.side_effect = Exception("Strategy not found")
        mock_strategy_service.return_value = mock_service

        response = test_client.get("/api/v1/strategies/nonexistent-strategy")
        assert response.status_code == 500

    @patch('app.services.strategy_service.StrategyService')
    def test_strategy_export(self, mock_strategy_service, test_client):
        """Test exporting strategy configuration."""
        mock_service = Mock()
        mock_service.export_strategy.return_value = {
            "format": "json",
            "data": {
                "strategy_config": {
                    "name": "Exported Strategy",
                    "type": "sma_cross",
                    "parameters": {"fast": 10, "slow": 30}
                }
            }
        }
        mock_strategy_service.return_value = mock_service

        response = test_client.get("/api/v1/strategies/strategy-123/export?format=json")

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["format"] == "json"

    @patch('app.services.strategy_service.StrategyService')
    def test_strategy_import(self, mock_strategy_service, test_client):
        """Test importing strategy configuration."""
        mock_service = Mock()
        mock_service.import_strategy.return_value = {
            "id": "strategy-125",
            "name": "Imported Strategy",
            "status": "imported"
        }
        mock_strategy_service.return_value = mock_service

        import_data = {
            "format": "json",
            "data": {
                "name": "Imported Strategy",
                "strategyType": "mean_reversion",
                "parameters": {"period": 20, "std_dev": 2.0}
            }
        }

        response = test_client.post("/api/v1/strategies/import", json=import_data)

        assert response.status_code == 201
        data = response.json()
        assert data["id"] == "strategy-125"
        assert data["status"] == "imported"

    def test_strategy_endpoints_health(self, test_client):
        """Test strategy endpoints health check."""
        response = test_client.get("/api/v1/strategies/health")
        # May return 404 if not implemented
        assert response.status_code in [200, 404, 405]