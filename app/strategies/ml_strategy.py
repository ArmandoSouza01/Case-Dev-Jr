"""
Machine Learning enhanced trading strategy.
"""
import backtrader as bt
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
# Re-export commonly mocked estimators so tests can patch them from this module
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.neural_network import MLPClassifier
from typing import Dict, Any, Optional

from .base import BaseStrategy


class MLStrategy(BaseStrategy):
    """
    Machine Learning Strategy using Logistic Regression.

    Uses technical indicators as features to predict price direction.
    Combines ML predictions with trend following signals.
    """

    params = (
        ('lookback_window', 60),  # Window for feature calculation
        ('prediction_threshold', 0.6),  # ML prediction confidence threshold
        ('retrain_frequency', 252),  # Retrain model every N bars (daily = 1 year)
        ('min_training_samples', 500),  # Minimum samples for training
        ('sma_fast', 20),
        ('sma_slow', 50),
        ('model_type', 'logistic_regression'),  # Model type parameter
        ('features', ['returns', 'rsi', 'sma_ratio', 'volatility']),  # Features parameter
        ('train_window', 500),  # Training window parameter
    )

    def __init__(self):
        super().__init__()

        # Technical indicators for features - created lazily in calculate_features
        self.sma_fast = None
        self.sma_slow = None
        self.rsi = None
        self.macd = None
        self.bollinger = None

        # ML components
        self.model = LogisticRegression(random_state=42)
        self.scaler = StandardScaler()
        self.is_trained = False
        self.last_retrain_bar = 0

        # Store historical data for training
        self.feature_history = []
        self.target_history = []

        self.logger.info(
            "ML strategy initialized",
            lookback_window=self.params.lookback_window,
            prediction_threshold=self.params.prediction_threshold,
            retrain_frequency=self.params.retrain_frequency
        )

    def calculate_features(self) -> Optional[np.ndarray]:
        """Calculate feature vector for current bar."""
        try:
            # Minimum data required to compute stable features
            min_required = max(int(self.params.lookback_window), int(self.params.sma_slow), 20, 14)
            if len(self.data) < min_required:
                return None

            # Collect recent close prices (current bar and previous bars)
            def recent_closes(n):
                return np.array([self.data.close[-i] for i in range(0, n)], dtype=float)[::-1]

            close = float(self.data.close[0])

            p_fast = int(self.params.sma_fast)
            p_slow = int(self.params.sma_slow)

            if len(self.data) < p_slow or len(self.data) < p_fast:
                return None

            sma_fast = recent_closes(p_fast).mean()
            sma_slow = recent_closes(p_slow).mean()

            # Returns over different periods (safe guards)
            returns_1 = (close / float(self.data.close[-1]) - 1) if len(self.data) > 1 else 0.0
            returns_5 = (close / float(self.data.close[-5]) - 1) if len(self.data) > 5 else 0.0
            returns_10 = (close / float(self.data.close[-10]) - 1) if len(self.data) > 10 else 0.0

            # RSI (manual, safe)
            rsi_period = 14
            if len(self.data) >= rsi_period + 1:
                closes_rsi = recent_closes(rsi_period + 1)
                deltas = np.diff(closes_rsi)
                gains = np.where(deltas > 0, deltas, 0.0)
                losses = np.where(deltas < 0, -deltas, 0.0)
                avg_gain = gains.mean() if gains.size > 0 else 0.0
                avg_loss = losses.mean() if losses.size > 0 else 0.0
                rs = avg_gain / (avg_loss + 1e-8)
                rsi_val = 100.0 - (100.0 / (1.0 + rs))
            else:
                rsi_val = 50.0

            # Volatility: std of returns over lookback window
            lookback = int(self.params.lookback_window)
            if len(self.data) >= lookback + 1:
                closes_lb = recent_closes(lookback + 1)
                ret_series = np.diff(closes_lb) / closes_lb[:-1]
                volatility = float(np.std(ret_series))
            else:
                volatility = 0.0

            # Bollinger mid as simple moving average over 20
            bb_period = 20
            if len(self.data) >= bb_period:
                bb_mid = recent_closes(bb_period).mean()
            else:
                bb_mid = sma_fast

            # Volume features
            volume = float(self.data.volume[0])
            vol_vals = [float(self.data.volume[-i]) for i in range(1, 21) if len(self.data) > i]
            avg_volume = float(np.mean(vol_vals)) if len(vol_vals) > 0 else volume

            # Build feature vector with safe divides
            def safe_div(a, b):
                return (a / b) if (b and b != 0) else 0.0

            features = [
                safe_div((sma_fast - sma_slow), sma_slow),
                safe_div((close - sma_fast), sma_fast),
                safe_div((close - sma_slow), sma_slow),
                rsi_val / 100.0,
                0.0,  # placeholder for MACD line
                0.0,  # placeholder for MACD signal
                safe_div((close - bb_mid), bb_mid),
                returns_1,
                returns_5,
                returns_10,
                safe_div(volume, avg_volume),
            ]

            return np.array(features).reshape(1, -1)

        except Exception as e:
            self.logger.error(f"Error calculating features: {e}")
            return None
    def calculate_target(self, offset: int = 1) -> Optional[int]:
        """Calculate target for training (1 if price goes up, 0 if down)."""
        try:
            if len(self.data) <= offset:
                return None

            current_close = self.data.close[-offset]
            future_close = self.data.close[0]

            return 1 if future_close > current_close else 0

        except Exception as e:
            self.logger.error(f"Error calculating target: {e}")
            return None

    def update_training_data(self):
        """Update training data with current features and target."""
        if len(self.data) < self.params.lookback_window + 1:
            return

        # Calculate features for previous bar
        try:
            features = self.calculate_features()
            target = self.calculate_target(offset=1)

            if features is not None and target is not None:
                self.feature_history.append(features.flatten())
                self.target_history.append(target)

                # Keep only recent data to avoid memory issues
                max_history = self.params.retrain_frequency * 4
                if len(self.feature_history) > max_history:
                    self.feature_history = self.feature_history[-max_history:]
                    self.target_history = self.target_history[-max_history:]

        except Exception as e:
            self.logger.error(f"Error updating training data: {e}")

    def train_model(self):
        """Train the ML model."""
        try:
            if len(self.feature_history) < self.params.min_training_samples:
                self.logger.info(
                    f"Not enough training samples: {len(self.feature_history)}"
                )
                return

            X = np.array(self.feature_history)
            y = np.array(self.target_history)

            # Scale features
            X_scaled = self.scaler.fit_transform(X)

            # Train model
            self.model.fit(X_scaled, y)
            self.is_trained = True
            self.last_retrain_bar = len(self.data)

            # Log training metrics
            train_score = self.model.score(X_scaled, y)
            self.logger.info(
                f"Model retrained - Accuracy: {train_score:.3f}, "
                f"Samples: {len(X)}"
            )

        except Exception as e:
            self.logger.error(f"Error training model: {e}")
            self.is_trained = False

    def predict_direction(self) -> Optional[float]:
        """Predict price direction using ML model."""
        if not self.is_trained:
            return None

        try:
            features = self.calculate_features()
            if features is None:
                return None

            X_scaled = self.scaler.transform(features)
            probability = self.model.predict_proba(X_scaled)[0, 1]  # Probability of up

            return probability

        except Exception as e:
            self.logger.error(f"Error making prediction: {e}")
            return None

    def strategy_logic(self):
        """ML-enhanced strategy logic."""
        # Update training data
        self.update_training_data()

        # Retrain model periodically
        bars_since_retrain = len(self.data) - self.last_retrain_bar
        if (not self.is_trained or
            bars_since_retrain >= self.params.retrain_frequency):
            self.train_model()

        # Skip if model not ready
        if not self.is_trained:
            return

        # Get ML prediction
        ml_probability = self.predict_direction()
        if ml_probability is None:
            return

        # Traditional trend following signal
        trend_signal = None
        if len(self.sma_fast) > 0 and len(self.sma_slow) > 0:
            if self.sma_fast[0] > self.sma_slow[0]:
                trend_signal = "up"
            else:
                trend_signal = "down"

        if not self.position:  # Not in market
            # Buy if ML predicts up with high confidence AND trend is up
            if (ml_probability > self.params.prediction_threshold and
                trend_signal == "up"):

                self.log_signal(
                    "ML BUY",
                    ml_probability=ml_probability,
                    trend_signal=trend_signal
                )
                self.enter_long()

        else:  # In market
            # Exit if ML predicts down with high confidence OR trend turns down
            if (ml_probability < (1 - self.params.prediction_threshold) or
                trend_signal == "down"):

                self.log_signal(
                    "ML SELL",
                    ml_probability=ml_probability,
                    trend_signal=trend_signal
                )
                self.exit_position()