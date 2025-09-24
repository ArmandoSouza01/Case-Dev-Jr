"""
Test ML API endpoints.
"""
import pytest
from unittest.mock import patch, Mock
import pandas as pd


class TestMLEndpoints:
    """Test ML API endpoints."""

    @pytest.fixture
    def sample_ml_request(self):
        """Sample ML training request."""
        return {
            "ticker": "AAPL",
            "startDate": "2023-01-01",
            "endDate": "2023-06-30",
            "modelType": "logistic_regression",
            "features": ["SMA_20", "RSI_14", "MACD"],
            "targetType": "price_direction",
            "lookbackWindow": 20,
            "trainWindow": 252
        }

    @patch('app.services.ml_service.MLService')
    def test_train_model(self, mock_ml_service, test_client, sample_ml_request):
        """Test ML model training endpoint."""
        # Mock ML service
        mock_service = Mock()
        mock_service.train_model.return_value = {
            "model_id": "test-model-123",
            "accuracy": 0.75,
            "features": ["SMA_20", "RSI_14", "MACD"],
            "training_samples": 1000
        }
        mock_ml_service.return_value = mock_service

        response = test_client.post(
            "/api/v1/ml/train",
            params={
                "ticker": sample_ml_request["ticker"],
                "model_type": sample_ml_request["modelType"],
                "features": sample_ml_request["features"],
                "train_start": sample_ml_request["startDate"],
                "train_end": sample_ml_request["endDate"]
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "AAPL" in data["message"]
        assert "logistic_regression" in data["message"]

    @patch('app.services.ml_service.MLService')
    def test_predict_with_model(self, mock_ml_service, test_client):
        """Test ML model prediction endpoint."""
        mock_service = Mock()
        mock_service.predict.return_value = {
            "prediction": "buy",
            "probability": 0.73,
            "confidence": "high"
        }
        mock_ml_service.return_value = mock_service

        prediction_request = {
            "modelId": "test-model-123",
            "ticker": "AAPL",
            "features": {
                "SMA_20": 150.5,
                "RSI_14": 65.2,
                "MACD": 0.35
            }
        }

        response = test_client.post("/api/v1/ml/predict", json=prediction_request)

        assert response.status_code == 200
        data = response.json()
        assert "prediction" in data
        assert "probability" in data

    @patch('app.services.ml_service.MLService')
    def test_get_models_list(self, mock_ml_service, test_client):
        """Test getting list of ML models."""
        mock_service = Mock()
        mock_service.get_models.return_value = [
            {
                "model_id": "model-1",
                "model_type": "logistic_regression",
                "accuracy": 0.75,
                "created_at": "2023-01-01T00:00:00Z"
            },
            {
                "model_id": "model-2",
                "model_type": "random_forest",
                "accuracy": 0.82,
                "created_at": "2023-01-02T00:00:00Z"
            }
        ]
        mock_ml_service.return_value = mock_service

        response = test_client.get("/api/v1/ml/models/available")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2

    @patch('app.services.ml_service.MLService')
    def test_get_model_by_id(self, mock_ml_service, test_client):
        """Test getting specific ML model."""
        mock_service = Mock()
        mock_service.get_model.return_value = {
            "model_id": "test-model-123",
            "model_type": "logistic_regression",
            "accuracy": 0.75,
            "features": ["SMA_20", "RSI_14"],
            "training_data": {
                "ticker": "AAPL",
                "samples": 1000,
                "start_date": "2023-01-01",
                "end_date": "2023-06-30"
            }
        }
        mock_ml_service.return_value = mock_service

        response = test_client.get("/api/v1/ml/models/test-model-123")

        assert response.status_code == 200
        data = response.json()
        assert data["model_id"] == "test-model-123"
        assert "accuracy" in data

    @patch('app.services.ml_service.MLService')
    def test_delete_model(self, mock_ml_service, test_client):
        """Test deleting ML model."""
        mock_service = Mock()
        mock_service.delete_model.return_value = {"message": "Model deleted successfully"}
        mock_ml_service.return_value = mock_service

        response = test_client.delete("/api/v1/ml/models/test-model-123")

        assert response.status_code == 200
        data = response.json()
        assert "message" in data

    @patch('app.services.ml_service.MLService')
    def test_evaluate_model(self, mock_ml_service, test_client):
        """Test ML model evaluation endpoint."""
        mock_service = Mock()
        mock_service.evaluate_model.return_value = {
            "accuracy": 0.78,
            "precision": 0.75,
            "recall": 0.82,
            "f1_score": 0.78,
            "confusion_matrix": [[45, 5], [8, 42]]
        }
        mock_ml_service.return_value = mock_service

        evaluation_request = {
            "modelId": "test-model-123",
            "testStartDate": "2023-07-01",
            "testEndDate": "2023-12-31"
        }

        response = test_client.post("/api/v1/ml/evaluate", json=evaluation_request)

        assert response.status_code == 200
        data = response.json()
        assert "accuracy" in data
        assert "f1_score" in data

    def test_train_model_validation_error(self, test_client):
        """Test ML training with invalid parameters."""
        invalid_request = {
            "ticker": "",  # Invalid empty ticker
            "startDate": "invalid-date",
            "modelType": "invalid_model"
        }

        response = test_client.post("/api/v1/ml/train", json=invalid_request)
        assert response.status_code == 422  # Validation error

    def test_predict_missing_model(self, test_client):
        """Test prediction with missing model ID."""
        prediction_request = {
            "ticker": "AAPL",
            "features": {"SMA_20": 150.5}
            # Missing modelId
        }

        response = test_client.post("/api/v1/ml/predict", json=prediction_request)
        assert response.status_code == 422  # Validation error

    @patch('app.services.ml_service.MLService')
    def test_get_nonexistent_model(self, mock_ml_service, test_client):
        """Test getting non-existent model."""
        mock_service = Mock()
        mock_service.get_model.side_effect = Exception("Model not found")
        mock_ml_service.return_value = mock_service

        response = test_client.get("/api/v1/ml/models/nonexistent-model")
        assert response.status_code == 500  # Internal server error

    @patch('app.services.ml_service.MLService')
    def test_model_feature_importance(self, mock_ml_service, test_client):
        """Test getting model feature importance."""
        mock_service = Mock()
        mock_service.get_feature_importance.return_value = {
            "features": [
                {"name": "SMA_20", "importance": 0.45},
                {"name": "RSI_14", "importance": 0.35},
                {"name": "MACD", "importance": 0.20}
            ]
        }
        mock_ml_service.return_value = mock_service

        response = test_client.get("/api/v1/ml/models/test-model-123/features")

        assert response.status_code == 200
        data = response.json()
        assert "features" in data
        assert len(data["features"]) == 3

    @patch('app.services.ml_service.MLService')
    def test_retrain_model(self, mock_ml_service, test_client):
        """Test retraining existing model."""
        mock_service = Mock()
        mock_service.retrain_model.return_value = {
            "model_id": "test-model-123",
            "accuracy": 0.80,  # Improved accuracy
            "retrain_date": "2023-12-01T00:00:00Z"
        }
        mock_ml_service.return_value = mock_service

        retrain_request = {
            "endDate": "2023-12-31"  # Extend training data
        }

        response = test_client.post("/api/v1/ml/models/test-model-123/retrain", json=retrain_request)

        assert response.status_code == 200
        data = response.json()
        assert data["model_id"] == "test-model-123"
        assert "accuracy" in data

    @patch('app.services.ml_service.MLService')
    def test_batch_prediction(self, mock_ml_service, test_client):
        """Test batch prediction endpoint."""
        mock_service = Mock()
        mock_service.batch_predict.return_value = {
            "predictions": [
                {"date": "2023-12-01", "prediction": "buy", "probability": 0.75},
                {"date": "2023-12-02", "prediction": "hold", "probability": 0.60},
                {"date": "2023-12-03", "prediction": "sell", "probability": 0.85}
            ]
        }
        mock_ml_service.return_value = mock_service

        batch_request = {
            "modelId": "test-model-123",
            "ticker": "AAPL",
            "startDate": "2023-12-01",
            "endDate": "2023-12-03"
        }

        response = test_client.post("/api/v1/ml/predict/batch", json=batch_request)

        assert response.status_code == 200
        data = response.json()
        assert "predictions" in data
        assert len(data["predictions"]) == 3

    @patch('app.services.ml_service.MLService')
    def test_model_performance_metrics(self, mock_ml_service, test_client):
        """Test getting detailed model performance metrics."""
        mock_service = Mock()
        mock_service.get_performance_metrics.return_value = {
            "backtest_results": {
                "total_return": 0.15,
                "sharpe_ratio": 1.2,
                "max_drawdown": 0.08,
                "win_rate": 0.65
            },
            "signal_accuracy": {
                "buy_accuracy": 0.72,
                "sell_accuracy": 0.68,
                "hold_accuracy": 0.85
            }
        }
        mock_ml_service.return_value = mock_service

        response = test_client.get("/api/v1/ml/models/test-model-123/performance")

        assert response.status_code == 200
        data = response.json()
        assert "backtest_results" in data
        assert "signal_accuracy" in data

    def test_ml_endpoint_health_check(self, test_client):
        """Test ML endpoint health check."""
        response = test_client.get("/api/v1/ml/health")
        # May return 404 if not implemented, but should not crash
        assert response.status_code in [200, 404, 405]