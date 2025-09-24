"""
Machine Learning enhanced trading strategy.
"""
import backtrader as bt
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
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

        # Technical indicators for features
        self.sma_fast = bt.indicators.SimpleMovingAverage(
            self.data.close, period=self.params.sma_fast
        )
        self.sma_slow = bt.indicators.SimpleMovingAverage(
            self.data.close, period=self.params.sma_slow
        )
        self.rsi = bt.indicators.RelativeStrengthIndex(self.data.close, period=14)
        self.macd = bt.indicators.MACD(self.data.close)
        self.bollinger = bt.indicators.BollingerBands(self.data.close, period=20)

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
            if (len(self.data) < self.params.lookback_window or
                len(self.sma_fast) == 0 or len(self.sma_slow) == 0 or
                len(self.rsi) == 0 or len(self.macd) == 0):
                return None

            # Price-based features
            close = self.data.close[0]
            sma_fast = self.sma_fast[0]
            sma_slow = self.sma_slow[0]

            # Returns over different periods
            returns_1 = (close / self.data.close[-1] - 1) if len(self.data) > 1 else 0
            returns_5 = (close / self.data.close[-5] - 1) if len(self.data) > 5 else 0
            returns_10 = (close / self.data.close[-10] - 1) if len(self.data) > 10 else 0

            # Volume features
            volume = self.data.volume[0]
            avg_volume = np.mean([self.data.volume[-i] for i in range(1, 21)
                                 if len(self.data) > i])

            features = [
                # Trend features
                (sma_fast - sma_slow) / sma_slow,  # SMA spread
                (close - sma_fast) / sma_fast,     # Price vs fast SMA
                (close - sma_slow) / sma_slow,     # Price vs slow SMA

                # Momentum features
                self.rsi[0] / 100.0,               # RSI normalized
                self.macd.lines.macd[0],           # MACD line
                self.macd.lines.signal[0],         # MACD signal

                # Volatility features
                (close - self.bollinger.lines.mid[0]) / self.bollinger.lines.mid[0],

                # Return features
                returns_1,
                returns_5,
                returns_10,

                # Volume features
                volume / avg_volume if avg_volume > 0 else 1.0,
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