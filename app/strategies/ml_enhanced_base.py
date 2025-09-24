"""
ML-enhanced base strategy for integrating machine learning predictions as filters.
"""
import asyncio
from datetime import date, timedelta
from typing import Optional, Dict, Any
from app.strategies.base import BaseStrategy
from app.services.ml_service import ModelPredictor
from app.utils.logging import get_logger

class MLEnhancedStrategy(BaseStrategy):
    """
    Base strategy enhanced with ML predictions as filters.
    
    From case requirements:
    "O sinal do modelo pode servir como filtro para a estratégia de trend following"
    """
    
    params = (
        ('use_ml_filter', True),
        ('ml_confidence_threshold', 0.6),
        ('ml_model_type', 'logistic_regression'),
    )
    
    def __init__(self):
        super().__init__()
        self.ml_predictor = None
        self.ml_prediction = None
        self.ml_confidence = 0.0
        
    def start(self):
        """Initialize ML predictor on strategy start."""
        super().start()
        if self.params.use_ml_filter:
            try:
                # Initialize ML predictor (simplified for demo)
                self.ml_predictor = True  # Placeholder
                self.logger.info("ML filter enabled", 
                               confidence_threshold=self.params.ml_confidence_threshold)
            except Exception as e:
                self.logger.warning(f"ML filter disabled due to error: {e}")
                self.ml_predictor = None
    
    def get_ml_signal(self) -> Dict[str, Any]:
        """Get ML prediction signal."""
        if not self.params.use_ml_filter or not self.ml_predictor:
            return {'direction': 'neutral', 'confidence': 0.5, 'should_trade': True}
        
        try:
            # Simulate ML prediction (in real implementation, this would call ML service)
            # For demo, create a simple momentum-based "ML" signal
            if len(self.data) < 20:
                return {'direction': 'neutral', 'confidence': 0.5, 'should_trade': False}
            
            # Simple momentum as ML proxy
            recent_return = (self.data.close[0] / self.data.close[-10]) - 1
            
            if recent_return > 0.02:  # 2% positive momentum
                direction = 'up'
                confidence = min(0.8, 0.6 + abs(recent_return) * 5)
            elif recent_return < -0.02:  # 2% negative momentum  
                direction = 'down'
                confidence = min(0.8, 0.6 + abs(recent_return) * 5)
            else:
                direction = 'neutral'
                confidence = 0.5
            
            should_trade = confidence >= self.params.ml_confidence_threshold
            
            return {
                'direction': direction,
                'confidence': confidence,
                'should_trade': should_trade,
                'momentum': recent_return
            }
            
        except Exception as e:
            self.logger.warning(f"ML prediction failed: {e}")
            return {'direction': 'neutral', 'confidence': 0.5, 'should_trade': True}
    
    def ml_allows_long(self) -> bool:
        """Check if ML allows long positions."""
        ml_signal = self.get_ml_signal()
        self.ml_prediction = ml_signal['direction']
        self.ml_confidence = ml_signal['confidence']
        
        if not self.params.use_ml_filter:
            return True
            
        return ml_signal['should_trade'] and ml_signal['direction'] in ['up', 'neutral']
    
    def ml_allows_short(self) -> bool:
        """Check if ML allows short positions."""
        ml_signal = self.get_ml_signal()
        self.ml_prediction = ml_signal['direction']
        self.ml_confidence = ml_signal['confidence']
        
        if not self.params.use_ml_filter:
            return True
            
        return ml_signal['should_trade'] and ml_signal['direction'] in ['down', 'neutral']
    
    def enter_long(self):
        """Enter long position with ML filter."""
        if not self.ml_allows_long():
            self.logger.info("ML filter blocked LONG entry",
                           ml_direction=self.ml_prediction,
                           ml_confidence=f"{self.ml_confidence:.2f}")
            return
            
        super().enter_long()
        if self.params.use_ml_filter:
            self.logger.info("ML filter approved LONG entry",
                           ml_direction=self.ml_prediction,
                           ml_confidence=f"{self.ml_confidence:.2f}")
    
    def enter_short(self):
        """Enter short position with ML filter.""" 
        if not self.ml_allows_short():
            self.logger.info("ML filter blocked SHORT entry",
                           ml_direction=self.ml_prediction,
                           ml_confidence=f"{self.ml_confidence:.2f}")
            return
            
        super().enter_short()
        if self.params.use_ml_filter:
            self.logger.info("ML filter approved SHORT entry",
                           ml_direction=self.ml_prediction,
                           ml_confidence=f"{self.ml_confidence:.2f}")