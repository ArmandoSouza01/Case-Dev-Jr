"""
ML-Enhanced Trend Following Strategy.

Demonstrates ML integration as filter for trend following signals.
"""
import backtrader as bt
from .ml_enhanced_base import MLEnhancedStrategy

class MLTrendStrategy(MLEnhancedStrategy):
    """
    Trend following strategy enhanced with ML predictions as filters.
    
    From case requirements:
    "O sinal do modelo pode servir como filtro para a estratégia de trend following"
    
    Strategy Logic:
    1. Generate trend following signals (SMA crossover)
    2. Use ML prediction as filter
    3. Only trade when both technical and ML signals align
    """
    
    params = (
        ('fast_period', 10),
        ('slow_period', 30),
        ('use_ml_filter', True),
        ('ml_confidence_threshold', 0.65),
    )
    
    def __init__(self):
        super().__init__()
        
        # Technical indicators
        self.fast_sma = bt.indicators.SimpleMovingAverage(
            self.data.close, period=self.params.fast_period
        )
        self.slow_sma = bt.indicators.SimpleMovingAverage(
            self.data.close, period=self.params.slow_period
        )
        self.crossover = bt.indicators.CrossOver(self.fast_sma, self.slow_sma)
        
        # ML tracking
        self.ml_signals_used = 0
        self.ml_signals_blocked = 0
        
        self.logger.info(
            "ML-Enhanced Trend Strategy initialized",
            fast_period=self.params.fast_period,
            slow_period=self.params.slow_period,
            ml_filter=self.params.use_ml_filter,
            ml_threshold=self.params.ml_confidence_threshold
        )
    
    def strategy_logic(self):
        """Combined technical + ML strategy logic."""
        
        # Technical signal: SMA crossover
        technical_long_signal = not self.position and self.crossover > 0
        technical_short_signal = self.position and self.crossover < 0
        
        if technical_long_signal:
            # Technical says BUY, check ML filter
            ml_signal = self.get_ml_signal()
            
            if self.params.use_ml_filter:
                if ml_signal['should_trade'] and ml_signal['direction'] in ['up', 'neutral']:
                    self.logger.info(
                        "COMBINED SIGNAL: Technical BUY + ML APPROVED",
                        fast_sma=f"{self.fast_sma[0]:.2f}",
                        slow_sma=f"{self.slow_sma[0]:.2f}",
                        ml_direction=ml_signal['direction'],
                        ml_confidence=f"{ml_signal['confidence']:.2f}"
                    )
                    self.enter_long()
                    self.ml_signals_used += 1
                else:
                    self.logger.info(
                        "SIGNAL BLOCKED: Technical BUY but ML REJECTED",
                        fast_sma=f"{self.fast_sma[0]:.2f}",
                        slow_sma=f"{self.slow_sma[0]:.2f}",
                        ml_direction=ml_signal['direction'],
                        ml_confidence=f"{ml_signal['confidence']:.2f}"
                    )
                    self.ml_signals_blocked += 1
            else:
                # No ML filter, just use technical signal
                self.enter_long()
        
        elif technical_short_signal:
            # Technical says SELL
            self.logger.info(
                "TECHNICAL EXIT SIGNAL",
                fast_sma=f"{self.fast_sma[0]:.2f}",
                slow_sma=f"{self.slow_sma[0]:.2f}"
            )
            self.exit_position()
    
    def stop(self):
        """Log ML filter statistics on strategy stop."""
        super().stop()
        
        if self.params.use_ml_filter:
            total_ml_signals = self.ml_signals_used + self.ml_signals_blocked
            if total_ml_signals > 0:
                approval_rate = (self.ml_signals_used / total_ml_signals) * 100
                self.logger.info(
                    "ML Filter Statistics",
                    signals_approved=self.ml_signals_used,
                    signals_blocked=self.ml_signals_blocked,
                    approval_rate=f"{approval_rate:.1f}%"
                )