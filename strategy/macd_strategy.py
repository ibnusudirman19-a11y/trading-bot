"""
MACD (Moving Average Convergence Divergence) Strategy
"""
import pandas as pd
import ta
from typing import Dict, Any
from .base_strategy import BaseStrategy
from config import MACD_FAST, MACD_SLOW, MACD_SIGNAL

class MACDStrategy(BaseStrategy):
    """MACD based trading strategy"""
    
    def __init__(self):
        super().__init__("MACD Strategy")
        self.fast = MACD_FAST
        self.slow = MACD_SLOW
        self.signal = MACD_SIGNAL
    
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate MACD and generate crossover signal
        
        Args:
            data: OHLCV dataframe with 'Close' column
        
        Returns:
            Dictionary with MACD values and signal
        """
        if len(data) < self.slow:
            return {
                'macd': None,
                'signal_line': None,
                'histogram': None,
                'signal': "HOLD",
                'reason': f"Insufficient data (need {self.slow} bars)"
            }
        
        # Calculate MACD
        macd_indicator = ta.trend.MACD(
            close=data['Close'],
            window_slow=self.slow,
            window_fast=self.fast,
            window_sign=self.signal
        )
        
        macd_line = macd_indicator.macd()
        signal_line = macd_indicator.macd_signal()
        histogram = macd_indicator.macd_diff()
        
        current_macd = macd_line.iloc[-1]
        current_signal = signal_line.iloc[-1]
        current_hist = histogram.iloc[-1]
        
        prev_macd = macd_line.iloc[-2] if len(macd_line) > 1 else current_macd
        prev_signal = signal_line.iloc[-2] if len(signal_line) > 1 else current_signal
        
        # Detect crossover
        signal = self.get_crossover_signal(
            pd.Series([prev_macd, current_macd]),
            pd.Series([prev_signal, current_signal])
        )
        
        # Determine reason
        if signal == "BUY":
            reason = f"MACD crossed above signal line (bullish)"
        elif signal == "SELL":
            reason = f"MACD crossed below signal line (bearish)"
        else:
            if current_hist > 0:
                reason = f"MACD positive histogram (bullish momentum)"
            else:
                reason = f"MACD negative histogram (bearish momentum)"
        
        result = {
            'indicator': 'MACD',
            'macd': current_macd,
            'signal_line': current_signal,
            'histogram': current_hist,
            'signal': signal,
            'reason': reason,
            'fast': self.fast,
            'slow': self.slow,
            'signal_period': self.signal
        }
        
        self.last_signal = signal
        return result