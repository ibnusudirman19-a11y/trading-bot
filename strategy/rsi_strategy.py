"""
RSI (Relative Strength Index) Strategy
"""
import pandas as pd
import ta
from typing import Dict, Any
from .base_strategy import BaseStrategy
from config import RSI_PERIOD, RSI_OVERBOUGHT, RSI_OVERSOLD

class RSIStrategy(BaseStrategy):
    """RSI based trading strategy"""
    
    def __init__(self):
        super().__init__("RSI Strategy")
        self.period = RSI_PERIOD
        self.overbought = RSI_OVERBOUGHT
        self.oversold = RSI_OVERSOLD
    
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate RSI and generate signal
        
        Args:
            data: OHLCV dataframe with 'Close' column
        
        Returns:
            Dictionary with RSI value and signal
        """
        if len(data) < self.period:
            return {
                'rsi': None,
                'signal': "HOLD",
                'reason': f"Insufficient data (need {self.period} bars)"
            }
        
        # Calculate RSI
        rsi_indicator = ta.momentum.RSIIndicator(
            close=data['Close'], 
            window=self.period
        )
        rsi = rsi_indicator.rsi().iloc[-1]
        
        # Generate signal
        if pd.isna(rsi):
            signal = "HOLD"
            reason = "RSI value is NaN"
        elif rsi <= self.oversold:
            signal = "BUY"
            reason = f"RSI oversold: {rsi:.2f} <= {self.oversold}"
        elif rsi >= self.overbought:
            signal = "SELL"
            reason = f"RSI overbought: {rsi:.2f} >= {self.overbought}"
        else:
            signal = "HOLD"
            reason = f"RSI neutral: {rsi:.2f}"
        
        result = {
            'indicator': 'RSI',
            'period': self.period,
            'rsi': rsi,
            'signal': signal,
            'reason': reason,
            'overbought': self.overbought,
            'oversold': self.oversold
        }
        
        self.last_signal = signal
        return result