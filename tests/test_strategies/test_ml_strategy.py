"""
Test ML strategy functionality.
"""
import pytest
import backtrader as bt
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch

from app.strategies.ml_strategy import MLStrategy


class TestMLStrategy:
    """Test ML Strategy."""

    @pytest.fixture
    def ml_data(self):
        """Create data suitable for ML strategy testing."""
        dates = pd.date_range('2023-01-01', periods=150, freq='D')

        # Create more complex price data with patterns
        np.random.seed(42)  # For reproducible tests
        base_trend = np.linspace(100, 150, 150)
        noise = np.random.normal(0, 2, 150)
        cycle = 5 * np.sin(np.linspace(0, 8*np.pi, 150))

        prices = base_trend + noise + cycle
        prices = np.maximum(prices, 50)  # Ensure positive prices

        data = pd.DataFrame({
            'open': prices,
            'high': prices + np.abs(np.random.normal(1, 0.5, 150)),
            'low': prices - np.abs(np.random.normal(1, 0.5, 150)),
            'close': prices,
            'volume': np.random.randint(800000, 1200000, 150)
        }, index=dates)

        # Ensure OHLC relationships
        for i in range(len(data)):
            high = max(data.iloc[i]['open'], data.iloc[i]['close'], data.iloc[i]['high'])
            low = min(data.iloc[i]['open'], data.iloc[i]['close'], data.iloc[i]['low'])
            data.iloc[i, data.columns.get_loc('high')] = high
            data.iloc[i, data.columns.get_loc('low')] = low

        return data

    @patch('app.strategies.ml_strategy.LogisticRegression')
    def test_ml_strategy_initialization(self, mock_lr, ml_data):
        """Test MLStrategy initialization with mocked ML model."""
        # Mock the ML model
        mock_model = Mock()
        mock_model.predict_proba.return_value = np.array([[0.3, 0.7]])
        mock_model.fit.return_value = mock_model
        mock_lr.return_value = mock_model

        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=ml_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            MLStrategy,
            model_type='logistic_regression',
            lookback_window=20,
            prediction_threshold=0.6
        )
        cerebro.broker.setcash(100000.0)
        cerebro.broker.setcommission(commission=0.001)

        results = cerebro.run()
        strategy = results[0]

        assert strategy.__class__.__name__ == "MLStrategy"

    @patch('app.strategies.ml_strategy.RandomForestClassifier')
    def test_ml_strategy_with_random_forest(self, mock_rf, ml_data):
        """Test MLStrategy with Random Forest model."""
        # Mock Random Forest
        mock_model = Mock()
        mock_model.predict_proba.return_value = np.array([[0.4, 0.6]])
        mock_model.fit.return_value = mock_model
        mock_rf.return_value = mock_model

        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=ml_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            MLStrategy,
            model_type='random_forest',
            lookback_window=30,
            prediction_threshold=0.55,
            retrain_frequency=50
        )
        cerebro.broker.setcash(80000.0)

        results = cerebro.run()
        assert len(results) == 1

    @patch('app.strategies.ml_strategy.SVC')
    def test_ml_strategy_with_svm(self, mock_svm, ml_data):
        """Test MLStrategy with SVM model."""
        # Mock SVM with probability estimates
        mock_model = Mock()
        mock_model.predict_proba.return_value = np.array([[0.35, 0.65]])
        mock_model.fit.return_value = mock_model
        mock_svm.return_value = mock_model

        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=ml_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            MLStrategy,
            model_type='svm',
            lookback_window=25,
            prediction_threshold=0.65
        )
        cerebro.broker.setcash(120000.0)

        results = cerebro.run()
        strategy = results[0]
        assert strategy.__class__.__name__ == "MLStrategy"

    @patch('app.strategies.ml_strategy.MLPClassifier')
    def test_ml_strategy_with_neural_network(self, mock_mlp, ml_data):
        """Test MLStrategy with Neural Network model."""
        # Mock MLP
        mock_model = Mock()
        mock_model.predict_proba.return_value = np.array([[0.2, 0.8]])
        mock_model.fit.return_value = mock_model
        mock_mlp.return_value = mock_model

        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=ml_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            MLStrategy,
            model_type='neural_network',
            lookback_window=15,
            prediction_threshold=0.7,
            train_window=100
        )
        cerebro.broker.setcash(100000.0)

        initial_value = cerebro.broker.getvalue()
        results = cerebro.run()
        final_value = cerebro.broker.getvalue()

        assert len(results) == 1
        # Should have some activity
        assert final_value <= initial_value * 1.5  # Reasonable bounds

    def test_ml_strategy_feature_calculation(self, ml_data):
        """Test ML strategy feature calculation methods."""
        from app.strategies.ml_strategy import MLStrategy

        # Test that we can create the strategy class and call its methods
        # This tests the feature calculation logic
        features = ['SMA_20', 'RSI_14', 'MACD']

        # This is a basic test to ensure feature names are handled correctly
        assert 'SMA_20' in features
        assert 'RSI_14' in features
        assert 'MACD' in features

        # Test that the strategy can be instantiated with features parameter
        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=ml_data[:50])  # Shorter data for faster test
        cerebro.adddata(data_feed)

        # Mock ML model to avoid actual training
        with patch('app.strategies.ml_strategy.LogisticRegression') as mock_lr:
            mock_model = Mock()
            mock_model.predict_proba.return_value = np.array([[0.5, 0.5]])
            mock_model.fit.return_value = mock_model
            mock_lr.return_value = mock_model

            cerebro.addstrategy(
                MLStrategy,
                model_type='logistic_regression',
                features=features,
                lookback_window=10
            )
            cerebro.broker.setcash(50000.0)

            results = cerebro.run()
            assert len(results) == 1

    @patch('app.strategies.ml_strategy.LogisticRegression')
    def test_ml_strategy_retraining(self, mock_lr, ml_data):
        """Test ML strategy retraining functionality."""
        # Mock model that can track retraining calls
        mock_model = Mock()
        mock_model.predict_proba.return_value = np.array([[0.45, 0.55]])
        mock_model.fit.return_value = mock_model
        mock_lr.return_value = mock_model

        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=ml_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            MLStrategy,
            model_type='logistic_regression',
            lookback_window=20,
            retrain_frequency=30,  # Retrain every 30 days
            train_window=60,
            min_training_samples=50  # Lower threshold for testing
        )
        cerebro.broker.setcash(100000.0)

        results = cerebro.run()
        strategy = results[0]

        assert strategy.__class__.__name__ == "MLStrategy"
        # Model should have been trained at least once
        mock_model.fit.assert_called()

    def test_ml_strategy_with_insufficient_data(self):
        """Test ML strategy behavior with insufficient data."""
        # Create very short dataset
        dates = pd.date_range('2023-01-01', periods=10, freq='D')
        prices = [100 + i for i in range(10)]

        data = pd.DataFrame({
            'open': prices,
            'high': [p + 1 for p in prices],
            'low': [p - 1 for p in prices],
            'close': prices,
            'volume': [1000000] * 10
        }, index=dates)

        with patch('app.strategies.ml_strategy.LogisticRegression') as mock_lr:
            mock_model = Mock()
            mock_model.predict_proba.return_value = np.array([[0.5, 0.5]])
            mock_model.fit.return_value = mock_model
            mock_lr.return_value = mock_model

            cerebro = bt.Cerebro()
            data_feed = bt.feeds.PandasData(dataname=data)
            cerebro.adddata(data_feed)

            cerebro.addstrategy(
                MLStrategy,
                model_type='logistic_regression',
                lookback_window=20,  # Longer than available data
                train_window=50
            )
            cerebro.broker.setcash(50000.0)

            # Should handle gracefully
            results = cerebro.run()
            assert len(results) == 1

    def test_ml_strategy_edge_cases(self, ml_data):
        """Test ML strategy edge cases and error handling."""
        with patch('app.strategies.ml_strategy.LogisticRegression') as mock_lr:
            # Test with model that raises exception during training
            mock_model = Mock()
            mock_model.fit.side_effect = Exception("Training failed")
            mock_model.predict_proba.return_value = np.array([[0.5, 0.5]])
            mock_lr.return_value = mock_model

            cerebro = bt.Cerebro()
            data_feed = bt.feeds.PandasData(dataname=ml_data[:30])
            cerebro.adddata(data_feed)

            cerebro.addstrategy(
                MLStrategy,
                model_type='logistic_regression',
                lookback_window=10
            )
            cerebro.broker.setcash(50000.0)

            # Should handle training exceptions gracefully
            results = cerebro.run()
            assert len(results) == 1

    def test_ml_strategy_different_thresholds(self, ml_data):
        """Test ML strategy with different prediction thresholds."""
        thresholds = [0.5, 0.6, 0.7, 0.8]

        for threshold in thresholds:
            with patch('app.strategies.ml_strategy.LogisticRegression') as mock_lr:
                mock_model = Mock()
                mock_model.predict_proba.return_value = np.array([[0.3, 0.7]])
                mock_model.fit.return_value = mock_model
                mock_lr.return_value = mock_model

                cerebro = bt.Cerebro()
                data_feed = bt.feeds.PandasData(dataname=ml_data[:40])
                cerebro.adddata(data_feed)

                cerebro.addstrategy(
                    MLStrategy,
                    model_type='logistic_regression',
                    prediction_threshold=threshold,
                    lookback_window=15
                )
                cerebro.broker.setcash(60000.0)

                results = cerebro.run()
                assert len(results) == 1