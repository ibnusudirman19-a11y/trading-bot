"""
EMA (Exponential Moving Average) Strategy
"""
import pandas as pd
import ta
from typing import Dict, Any
from .base_strategy import BaseStrategy
from config import EMA_FAST, EMA_SLOW

class EMAStrategy(BaseStrategy):
    """EMA crossover trading strategy"""
    
    def __init__(self):
        super().__init__("EMA Strategy")
        self.fast_period = EMA_FAST
        self.slow_period = EMA_SLOW
    
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate EMAs and generate crossover signal
        
        Args:
            data: OHLCV dataframe with 'Close' column
        
        Returns:
            Dictionary with EMA values and signal
        """
        if len(data) < self.slow_period:
            return {
                'ema_fast': None,
                'ema_slow': None,
                'signal': "HOLD",
                'reason': f"Insufficient data (need {self.slow_period} bars)"
            }
        
        # Calculate EMAs
        ema_fast = ta.trend.EMAIndicator(
            close=data['Close'], 
            window=self.fast_period
        )
        ema_slow = ta.trend.EMAIndicator(
            close=data['Close'], 
            window=self.slow_period
        )
        
        ema_fast_values = ema_fast.ema_indicator()
        ema_slow_values = ema_slow.ema_indicator()
        
        current_ema_fast = ema_fast_values.iloc[-1]
        current_ema_slow = ema_slow_values.iloc[-1]
        prev_ema_fast = ema_fast_values.iloc[-2] if len(ema_fast_values) > 1 else current_ema_fast
        prev_ema_slow = ema_slow_values.iloc[-2] if len(ema_slow_values) > 1 else current_ema_slow
        
        # Detect crossover
        signal = self.get_crossover_signal(
            pd.Series([prev_ema_fast, current_ema_fast]),
            pd.Series([prev_ema_slow, current_ema_slow])
        )
        
        # Determine reason
        if signal == "BUY":
            reason = f"EMA{self.fast_period} crossed above EMA{self.slow_period}"
        elif signal == "SELL":
            reason = f"EMA{self.fast_period} crossed below EMA{self.slow_period}"
        else:
            if current_ema_fast > current_ema_slow:
                reason = f"EMA{self.fast_period} above EMA{self.slow_period} (uptrend)"
            else:
                reason = f"EMA{self.fast_period} below EMA{self.slow_period} (downtrend)"
        
        result = {
            'indicator': 'EMA',
            'ema_fast': current_ema_fast,
            'ema_slow': current_ema_slow,
            'signal': signal,
            'reason': reason,
            'fast_period': self.fast_period,
            'slow_period': self.slow_period
        }
        
        self.last_signal = signal
        return result