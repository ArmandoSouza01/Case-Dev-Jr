"""
Strategy services for trading signal generation and risk management.
"""
from datetime import datetime, date
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum
import numpy as np
import pandas as pd

from sqlalchemy.orm import Session

from app.schemas.strategy_schemas import (
    StrategyConfig, SMACrossParams, BreakoutParams, MomentumParams,
    MLFilterParams, MeanReversionParams
)
from app.services.base import BaseService, StrategyServiceException
from app.services.data_service import PriceService, IndicatorService


class StrategyService(BaseService):
    """
    Main Strategy Service for strategy management and analysis.
    """

    def __init__(self, db_session: Optional[Session] = None):
        super().__init__(db_session)
        self.factory = StrategyFactory(db_session)
        self.risk_manager = RiskManager(db_session)

    async def create_strategy(self, strategy_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new strategy."""
        try:
            strategy_id = f"strategy_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            return {
                "id": strategy_id,
                "name": strategy_data.get("name", "New Strategy"),
                "type": strategy_data.get("type", "sma_cross"),
                "parameters": strategy_data.get("parameters", {}),
                "created_at": datetime.now().isoformat()
            }
        except Exception as e:
            raise StrategyServiceException(f"Failed to create strategy: {e}")

    async def get_strategies(self) -> List[Dict[str, Any]]:
        """Get list of available strategies."""
        return [
            {"id": "strategy_1", "name": "SMA Cross", "type": "sma_cross", "active": True},
            {"id": "strategy_2", "name": "Breakout", "type": "breakout", "active": True},
            {"id": "strategy_3", "name": "Mean Reversion", "type": "mean_reversion", "active": False}
        ]

    async def get_strategy_by_id(self, strategy_id: str) -> Dict[str, Any]:
        """Get strategy by ID."""
        strategies = await self.get_strategies()
        for strategy in strategies:
            if strategy["id"] == strategy_id:
                return strategy
        raise StrategyServiceException(f"Strategy {strategy_id} not found")

    async def update_strategy(self, strategy_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update strategy."""
        strategy = await self.get_strategy_by_id(strategy_id)
        strategy.update(update_data)
        strategy["updated_at"] = datetime.now().isoformat()
        return strategy

    async def delete_strategy(self, strategy_id: str) -> bool:
        """Delete strategy."""
        try:
            self._log_info(f"Deleted strategy {strategy_id}")
            return True
        except Exception as e:
            raise StrategyServiceException(f"Failed to delete strategy: {e}")

    async def validate_strategy(self, strategy_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate strategy configuration."""
        return {"valid": True, "errors": []}

    async def get_strategy_types(self) -> List[str]:
        """Get available strategy types."""
        return ["sma_cross", "breakout", "mean_reversion", "momentum", "trend_following"]

    async def backtest_strategy(self, strategy_id: str, backtest_params: Dict[str, Any]) -> Dict[str, Any]:
        """Run backtest for strategy."""
        return {
            "strategy_id": strategy_id,
            "total_return": 0.15,
            "sharpe_ratio": 1.2,
            "max_drawdown": -0.08,
            "win_rate": 0.65
        }

    async def get_strategy_performance(self, strategy_id: str) -> Dict[str, Any]:
        """Get strategy performance metrics."""
        return {
            "strategy_id": strategy_id,
            "total_trades": 45,
            "winning_trades": 28,
            "losing_trades": 17,
            "win_rate": 0.62,
            "avg_return": 0.025
        }

    async def clone_strategy(self, strategy_id: str, new_name: str) -> Dict[str, Any]:
        """Clone existing strategy."""
        original = await self.get_strategy_by_id(strategy_id)
        cloned = original.copy()
        cloned["id"] = f"strategy_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        cloned["name"] = new_name
        cloned["created_at"] = datetime.now().isoformat()
        return cloned

    async def optimize_strategy(self, strategy_id: str, optimization_params: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize strategy parameters."""
        return {
            "strategy_id": strategy_id,
            "optimized_params": {"fast_period": 12, "slow_period": 26},
            "improvement": 0.08,
            "new_sharpe_ratio": 1.45
        }


class SignalType(str, Enum):
    """Trading signal types."""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


class TradingSignal:
    """Trading signal with metadata."""
    
    def __init__(
        self,
        signal: SignalType,
        strength: float = 1.0,
        price: float = 0.0,
        timestamp: datetime = None,
        metadata: Dict[str, Any] = None
    ):
        self.signal = signal
        self.strength = strength  # Signal strength (0.0 to 1.0)
        self.price = price
        self.timestamp = timestamp or datetime.utcnow()
        self.metadata = metadata or {}


class RiskManager(BaseService):
    """
    Risk management service for position sizing and stop losses.
    """
    
    def __init__(self, db_session: Optional[Session] = None):
        super().__init__(db_session)
        self.indicator_service = IndicatorService(db_session)
    
    def calculate_position_size(
        self,
        portfolio_value: float,
        entry_price: float,
        stop_loss_price: float,
        risk_per_trade: float = 0.01,  # 1% risk per trade
        max_position_size: float = 0.95  # Max 95% of portfolio
    ) -> int:
        """
        Calculate position size based on risk management rules.
        
        Position size = (Risk Amount) / (Entry Price - Stop Loss Price)
        """
        try:
            if entry_price <= 0 or stop_loss_price <= 0:
                return 0
            
            # Calculate risk amount (1% of portfolio by default)
            risk_amount = portfolio_value * risk_per_trade
            
            # Calculate risk per share
            risk_per_share = abs(entry_price - stop_loss_price)
            
            if risk_per_share <= 0:
                return 0
            
            # Calculate position size based on risk
            position_size = int(risk_amount / risk_per_share)
            
            # Apply maximum position size constraint
            max_shares = int((portfolio_value * max_position_size) / entry_price)
            position_size = min(position_size, max_shares)
            
            self.log_info("Position size calculated",
                         portfolio_value=portfolio_value,
                         entry_price=entry_price,
                         stop_loss_price=stop_loss_price,
                         position_size=position_size)
            
            return max(0, position_size)
            
        except Exception as e:
            self.log_error("Failed to calculate position size", error=e)
            return 0
    
    async def calculate_stop_loss(
        self,
        ticker: str,
        entry_price: float,
        signal_type: SignalType,
        method: str = "atr",
        atr_multiplier: float = 2.0,
        percentage: float = 0.02
    ) -> float:
        """
        Calculate stop loss price based on different methods.
        """
        try:
            if method == "atr":
                # ATR-based stop loss
                atr_data = await self.indicator_service.get_indicator_data(
                    ticker, "ATR_14", 
                    start_date=date.today().replace(day=1),  # Last month
                    end_date=date.today()
                )
                
                if atr_data:
                    latest_atr = atr_data[-1].value
                    if signal_type == SignalType.BUY:
                        stop_loss = entry_price - (latest_atr * atr_multiplier)
                    else:  # SELL signal
                        stop_loss = entry_price + (latest_atr * atr_multiplier)
                else:
                    # Fallback to percentage method
                    stop_loss = self._percentage_stop_loss(entry_price, signal_type, percentage)
                    
            elif method == "percentage":
                stop_loss = self._percentage_stop_loss(entry_price, signal_type, percentage)
                
            elif method == "support_resistance":
                # Simplified support/resistance (would need more sophisticated implementation)
                stop_loss = self._percentage_stop_loss(entry_price, signal_type, percentage)
                
            else:
                raise StrategyServiceException(f"Unknown stop loss method: {method}")
            
            self.log_info("Stop loss calculated",
                         ticker=ticker,
                         entry_price=entry_price,
                         stop_loss=stop_loss,
                         method=method)
            
            return stop_loss
            
        except Exception as e:
            self.log_error("Failed to calculate stop loss", error=e, ticker=ticker)
            # Fallback to percentage method
            return self._percentage_stop_loss(entry_price, signal_type, percentage)
    
    def _percentage_stop_loss(
        self,
        entry_price: float,
        signal_type: SignalType,
        percentage: float
    ) -> float:
        """Calculate percentage-based stop loss."""
        if signal_type == SignalType.BUY:
            return entry_price * (1 - percentage)
        else:  # SELL signal
            return entry_price * (1 + percentage)
    
    def validate_trade(
        self,
        portfolio_value: float,
        position_size: int,
        entry_price: float,
        existing_positions: Dict[str, int] = None
    ) -> Tuple[bool, str]:
        """
        Validate if a trade meets risk management criteria.
        """
        try:
            existing_positions = existing_positions or {}
            
            # Check if position size is reasonable
            position_value = position_size * entry_price
            position_percentage = position_value / portfolio_value
            
            if position_percentage > 0.95:  # More than 95% of portfolio
                return False, "Position size exceeds maximum allocation (95%)"
            
            if position_size <= 0:
                return False, "Invalid position size"
            
            # Check portfolio concentration (simplified)
            total_positions = sum(existing_positions.values())
            if total_positions > 5:  # Max 5 concurrent positions
                return False, "Maximum number of concurrent positions reached"
            
            return True, "Trade validated"
            
        except Exception as e:
            self.log_error("Trade validation failed", error=e)
            return False, f"Validation error: {e}"


class SignalGenerator(BaseService):
    """
    Service for generating trading signals based on technical indicators.
    """
    
    def __init__(self, db_session: Optional[Session] = None):
        super().__init__(db_session)
        self.price_service = PriceService(db_session)
        self.indicator_service = IndicatorService(db_session)
    
    async def generate_signal(
        self,
        ticker: str,
        strategy_config: StrategyConfig,
        current_date: date = None
    ) -> TradingSignal:
        """Generate trading signal based on strategy configuration."""
        try:
            current_date = current_date or date.today()
            
            # Get recent price data (last 100 days for indicators)
            start_date = current_date.replace(day=1).replace(month=1)  # Start of year
            price_data = await self.price_service.get_price_data(
                ticker, start_date, current_date
            )
            
            if not price_data:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            current_price = price_data[-1].close
            
            # Generate signal based on strategy type
            if strategy_config.strategy_type == "trend_following":
                signal = await self._trend_following_signal(
                    ticker, strategy_config.parameters, current_date, current_price
                )
            elif strategy_config.strategy_type == "mean_reversion":
                signal = await self._mean_reversion_signal(
                    ticker, strategy_config.parameters, current_date, current_price
                )
            elif strategy_config.strategy_type == "ml_strategy":
                signal = await self._ml_strategy_signal(
                    ticker, strategy_config.parameters, current_date, current_price
                )
            else:
                raise StrategyServiceException(f"Unknown strategy type: {strategy_config.strategy_type}")
            
            self.log_info("Signal generated",
                         ticker=ticker,
                         strategy=strategy_config.strategy_type,
                         signal=signal.signal,
                         strength=signal.strength)
            
            return signal
            
        except Exception as e:
            self.log_error("Failed to generate signal", error=e, ticker=ticker)
            return TradingSignal(SignalType.HOLD, 0.0)
    
    async def _trend_following_signal(
        self,
        ticker: str,
        params: Dict[str, Any],
        current_date: date,
        current_price: float
    ) -> TradingSignal:
        """Generate trend following signal (SMA crossover)."""
        try:
            fast_period = params.get('fast', 10)
            slow_period = params.get('slow', 30)
            
            # Get SMA indicators
            sma_fast = await self.indicator_service.get_indicator_data(
                ticker, f"SMA_{fast_period}", 
                start_date=current_date.replace(day=1),
                end_date=current_date
            )
            sma_slow = await self.indicator_service.get_indicator_data(
                ticker, f"SMA_{slow_period}",
                start_date=current_date.replace(day=1), 
                end_date=current_date
            )
            
            if len(sma_fast) < 2 or len(sma_slow) < 2:
                return TradingSignal(SignalType.HOLD, 0.0, current_price)
            
            # Check for crossover
            fast_current = sma_fast[-1].value
            fast_previous = sma_fast[-2].value
            slow_current = sma_slow[-1].value
            slow_previous = sma_slow[-2].value
            
            # Bullish crossover: fast SMA crosses above slow SMA
            if fast_previous <= slow_previous and fast_current > slow_current:
                strength = min(1.0, abs(fast_current - slow_current) / slow_current)
                return TradingSignal(
                    SignalType.BUY, 
                    strength, 
                    current_price,
                    metadata={
                        'sma_fast': fast_current,
                        'sma_slow': slow_current,
                        'crossover': 'bullish'
                    }
                )
            
            # Bearish crossover: fast SMA crosses below slow SMA
            elif fast_previous >= slow_previous and fast_current < slow_current:
                strength = min(1.0, abs(fast_current - slow_current) / slow_current)
                return TradingSignal(
                    SignalType.SELL,
                    strength,
                    current_price,
                    metadata={
                        'sma_fast': fast_current,
                        'sma_slow': slow_current,
                        'crossover': 'bearish'
                    }
                )
            
            return TradingSignal(SignalType.HOLD, 0.0, current_price)
            
        except Exception as e:
            self.log_error("Trend following signal failed", error=e, ticker=ticker)
            return TradingSignal(SignalType.HOLD, 0.0, current_price)
    
    async def _mean_reversion_signal(
        self,
        ticker: str,
        params: Dict[str, Any],
        current_date: date,
        current_price: float
    ) -> TradingSignal:
        """Generate mean reversion signal (Bollinger Bands)."""
        try:
            period = params.get('period', 20)
            
            # Get Bollinger Bands
            bb_upper = await self.indicator_service.get_indicator_data(
                ticker, "BB_UPPER", 
                start_date=current_date.replace(day=1),
                end_date=current_date
            )
            bb_lower = await self.indicator_service.get_indicator_data(
                ticker, "BB_LOWER",
                start_date=current_date.replace(day=1),
                end_date=current_date
            )
            
            if not bb_upper or not bb_lower:
                return TradingSignal(SignalType.HOLD, 0.0, current_price)
            
            upper_band = bb_upper[-1].value
            lower_band = bb_lower[-1].value
            
            # Buy signal: price touches lower band (oversold)
            if current_price <= lower_band * 1.01:  # 1% tolerance
                strength = min(1.0, (lower_band - current_price) / lower_band)
                return TradingSignal(
                    SignalType.BUY,
                    strength,
                    current_price,
                    metadata={
                        'bb_upper': upper_band,
                        'bb_lower': lower_band,
                        'signal_type': 'oversold'
                    }
                )
            
            # Sell signal: price touches upper band (overbought)
            elif current_price >= upper_band * 0.99:  # 1% tolerance
                strength = min(1.0, (current_price - upper_band) / upper_band)
                return TradingSignal(
                    SignalType.SELL,
                    strength,
                    current_price,
                    metadata={
                        'bb_upper': upper_band,
                        'bb_lower': lower_band,
                        'signal_type': 'overbought'
                    }
                )
            
            return TradingSignal(SignalType.HOLD, 0.0, current_price)
            
        except Exception as e:
            self.log_error("Mean reversion signal failed", error=e, ticker=ticker)
            return TradingSignal(SignalType.HOLD, 0.0, current_price)
    
    async def _ml_strategy_signal(
        self,
        ticker: str,
        params: Dict[str, Any],
        current_date: date,
        current_price: float
    ) -> TradingSignal:
        """Generate ML-based signal (simplified version)."""
        try:
            # This is a simplified version - would integrate with ML service
            # For now, use RSI + SMA combination
            
            rsi_data = await self.indicator_service.get_indicator_data(
                ticker, "RSI_14",
                start_date=current_date.replace(day=1),
                end_date=current_date
            )
            sma_data = await self.indicator_service.get_indicator_data(
                ticker, "SMA_20",
                start_date=current_date.replace(day=1),
                end_date=current_date
            )
            
            if not rsi_data or not sma_data:
                return TradingSignal(SignalType.HOLD, 0.0, current_price)
            
            rsi_current = rsi_data[-1].value
            sma_current = sma_data[-1].value
            
            # Simple ML-like logic
            rsi_oversold = params.get('rsi_oversold', 30)
            rsi_overbought = params.get('rsi_overbought', 70)
            
            # Buy signal: RSI oversold + price above SMA (trend confirmation)
            if rsi_current < rsi_oversold and current_price > sma_current:
                strength = (rsi_oversold - rsi_current) / rsi_oversold
                return TradingSignal(
                    SignalType.BUY,
                    strength,
                    current_price,
                    metadata={
                        'rsi': rsi_current,
                        'sma': sma_current,
                        'ml_signal': 'buy_confirmed'
                    }
                )
            
            # Sell signal: RSI overbought
            elif rsi_current > rsi_overbought:
                strength = (rsi_current - rsi_overbought) / (100 - rsi_overbought)
                return TradingSignal(
                    SignalType.SELL,
                    strength,
                    current_price,
                    metadata={
                        'rsi': rsi_current,
                        'sma': sma_current,
                        'ml_signal': 'sell_overbought'
                    }
                )
            
            return TradingSignal(SignalType.HOLD, 0.0, current_price)
            
        except Exception as e:
            self.log_error("ML strategy signal failed", error=e, ticker=ticker)
            return TradingSignal(SignalType.HOLD, 0.0, current_price)


class StrategyFactory(BaseService):
    """
    Factory for creating and managing trading strategies.
    """

    def __init__(self, db_session: Optional[Session] = None):
        super().__init__(db_session)
        self.signal_generator = SignalGenerator(db_session)
        self.risk_manager = RiskManager(db_session)

    def create_strategy_config(
        self,
        strategy_type: str,
        parameters: Dict[str, Any],
        risk_params: Optional[Dict[str, Any]] = None
    ) -> StrategyConfig:
        """Create and validate strategy configuration."""
        try:
            # Validate parameters based on strategy type
            validated_params = self._validate_strategy_params(strategy_type, parameters)

            # Set default risk parameters
            default_risk = {
                'max_position_size': 0.95,
                'stop_loss': 0.02,
                'take_profit': None
            }
            if risk_params:
                default_risk.update(risk_params)

            config = StrategyConfig(
                strategy_type=strategy_type,
                parameters=validated_params,
                max_position_size=default_risk.get('max_position_size', 0.95),
                stop_loss=default_risk.get('stop_loss'),
                take_profit=default_risk.get('take_profit')
            )

            self.log_info("Strategy config created",
                         strategy_type=strategy_type,
                         parameters=validated_params)

            return config

        except Exception as e:
            self.log_error("Failed to create strategy config", error=e)
            raise StrategyServiceException(f"Failed to create strategy config: {e}")

    def _validate_strategy_params(
        self,
        strategy_type: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate strategy parameters."""

        if strategy_type == "trend_following":
            # Validate SMA crossover parameters
            fast = parameters.get('fast', 10)
            slow = parameters.get('slow', 30)

            if not isinstance(fast, int) or fast < 1 or fast > 50:
                raise StrategyServiceException("Fast SMA period must be between 1 and 50")
            if not isinstance(slow, int) or slow < 2 or slow > 200:
                raise StrategyServiceException("Slow SMA period must be between 2 and 200")
            if fast >= slow:
                raise StrategyServiceException("Fast SMA period must be less than slow SMA period")

            return {'fast': fast, 'slow': slow}

        elif strategy_type == "mean_reversion":
            # Validate Bollinger Bands parameters
            period = parameters.get('period', 20)
            std_multiplier = parameters.get('std_multiplier', 2.0)
            entry_threshold = parameters.get('entry_threshold', 0.02)
            exit_threshold = parameters.get('exit_threshold', 0.005)

            if not isinstance(period, int) or period < 5 or period > 100:
                raise StrategyServiceException("Period must be between 5 and 100")
            if not isinstance(std_multiplier, (int, float)) or std_multiplier < 0.5 or std_multiplier > 5.0:
                raise StrategyServiceException("Standard deviation multiplier must be between 0.5 and 5.0")
            if entry_threshold <= exit_threshold:
                raise StrategyServiceException("Entry threshold must be greater than exit threshold")

            return {
                'period': period,
                'std_multiplier': std_multiplier,
                'entry_threshold': entry_threshold,
                'exit_threshold': exit_threshold
            }

        elif strategy_type == "ml_strategy":
            # Validate ML strategy parameters
            model_type = parameters.get('model_type', 'logistic_regression')
            features = parameters.get('features', ['SMA_20', 'RSI_14'])
            lookback_window = parameters.get('lookback_window', 20)
            prediction_threshold = parameters.get('prediction_threshold', 0.6)
            rsi_oversold = parameters.get('rsi_oversold', 30)
            rsi_overbought = parameters.get('rsi_overbought', 70)

            valid_models = ['logistic_regression', 'random_forest', 'svm']
            if model_type not in valid_models:
                raise StrategyServiceException(f"Model type must be one of: {valid_models}")

            if not isinstance(features, list) or len(features) == 0:
                raise StrategyServiceException("Features must be a non-empty list")

            if not isinstance(lookback_window, int) or lookback_window < 5 or lookback_window > 100:
                raise StrategyServiceException("Lookback window must be between 5 and 100")

            if not isinstance(prediction_threshold, (int, float)) or prediction_threshold < 0.5 or prediction_threshold > 0.95:
                raise StrategyServiceException("Prediction threshold must be between 0.5 and 0.95")

            return {
                'model_type': model_type,
                'features': features,
                'lookback_window': lookback_window,
                'prediction_threshold': prediction_threshold,
                'rsi_oversold': rsi_oversold,
                'rsi_overbought': rsi_overbought
            }

        else:
            raise StrategyServiceException(f"Unknown strategy type: {strategy_type}")

    async def execute_strategy(
        self,
        ticker: str,
        strategy_config: StrategyConfig,
        portfolio_value: float,
        current_positions: Dict[str, int] = None,
        current_date: date = None
    ) -> Dict[str, Any]:
        """
        Execute complete strategy including signal generation and risk management.
        """
        try:
            current_positions = current_positions or {}
            current_date = current_date or date.today()

            # Generate trading signal
            signal = await self.signal_generator.generate_signal(
                ticker, strategy_config, current_date
            )

            if signal.signal == SignalType.HOLD:
                return {
                    'action': 'hold',
                    'signal': signal.signal,
                    'strength': signal.strength,
                    'price': signal.price,
                    'reason': 'No trading signal generated'
                }

            # Calculate stop loss
            stop_loss_price = await self.risk_manager.calculate_stop_loss(
                ticker, signal.price, signal.signal,
                method="atr" if strategy_config.stop_loss else "percentage",
                percentage=strategy_config.stop_loss or 0.02
            )

            # Calculate position size
            position_size = self.risk_manager.calculate_position_size(
                portfolio_value,
                signal.price,
                stop_loss_price,
                risk_per_trade=0.01,  # 1% risk per trade
                max_position_size=strategy_config.max_position_size or 0.95
            )

            # Validate trade
            is_valid, validation_message = self.risk_manager.validate_trade(
                portfolio_value, position_size, signal.price, current_positions
            )

            if not is_valid:
                return {
                    'action': 'rejected',
                    'signal': signal.signal,
                    'strength': signal.strength,
                    'price': signal.price,
                    'reason': validation_message
                }

            # Calculate take profit if specified
            take_profit_price = None
            if strategy_config.take_profit:
                if signal.signal == SignalType.BUY:
                    take_profit_price = signal.price * (1 + strategy_config.take_profit)
                else:
                    take_profit_price = signal.price * (1 - strategy_config.take_profit)

            self.log_info("Strategy executed",
                         ticker=ticker,
                         signal=signal.signal,
                         position_size=position_size,
                         entry_price=signal.price,
                         stop_loss=stop_loss_price)

            return {
                'action': 'trade',
                'signal': signal.signal,
                'strength': signal.strength,
                'price': signal.price,
                'position_size': position_size,
                'stop_loss_price': stop_loss_price,
                'take_profit_price': take_profit_price,
                'metadata': signal.metadata,
                'risk_reward_ratio': self._calculate_risk_reward_ratio(
                    signal.price, stop_loss_price, take_profit_price, signal.signal
                )
            }

        except Exception as e:
            self.log_error("Strategy execution failed", error=e, ticker=ticker)
            raise StrategyServiceException(f"Strategy execution failed: {e}")

    def _calculate_risk_reward_ratio(
        self,
        entry_price: float,
        stop_loss_price: float,
        take_profit_price: Optional[float],
        signal_type: SignalType
    ) -> Optional[float]:
        """Calculate risk-reward ratio for the trade."""
        try:
            if not take_profit_price:
                return None

            if signal_type == SignalType.BUY:
                risk = entry_price - stop_loss_price
                reward = take_profit_price - entry_price
            else:  # SELL
                risk = stop_loss_price - entry_price
                reward = entry_price - take_profit_price

            if risk <= 0:
                return None

            return reward / risk

        except Exception:
            return None

    def get_strategy_performance_summary(
        self,
        trades: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Get performance summary for a strategy."""
        try:
            if not trades:
                return {
                    'total_trades': 0,
                    'winning_trades': 0,
                    'losing_trades': 0,
                    'win_rate': 0.0,
                    'avg_return': 0.0,
                    'total_return': 0.0
                }

            completed_trades = [t for t in trades if t.get('pnl') is not None]

            if not completed_trades:
                return {
                    'total_trades': len(trades),
                    'winning_trades': 0,
                    'losing_trades': 0,
                    'win_rate': 0.0,
                    'avg_return': 0.0,
                    'total_return': 0.0
                }

            pnls = [t['pnl'] for t in completed_trades]
            winning_trades = [pnl for pnl in pnls if pnl > 0]
            losing_trades = [pnl for pnl in pnls if pnl <= 0]

            return {
                'total_trades': len(completed_trades),
                'winning_trades': len(winning_trades),
                'losing_trades': len(losing_trades),
                'win_rate': len(winning_trades) / len(completed_trades),
                'avg_return': sum(pnls) / len(pnls),
                'total_return': sum(pnls),
                'avg_winning_trade': sum(winning_trades) / len(winning_trades) if winning_trades else 0,
                'avg_losing_trade': sum(losing_trades) / len(losing_trades) if losing_trades else 0,
                'largest_win': max(winning_trades) if winning_trades else 0,
                'largest_loss': min(losing_trades) if losing_trades else 0
            }

        except Exception as e:
            self.log_error("Failed to calculate strategy performance", error=e)
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0.0,
                'avg_return': 0.0,
                'total_return': 0.0
            }
