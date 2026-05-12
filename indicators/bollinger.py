"""
Bollinger Bands Indicator
Mengukur volatilitas dan overbought/oversold
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple

class BollingerBands:
    """
    Bollinger Bands - Menentukan overbought/oversold berdasarkan volatilitas
    Formula:
    - Middle Band = SMA(20)
    - Upper Band = SMA(20) + (2 * StdDev)
    - Lower Band = SMA(20) - (2 * StdDev)
    """
    
    def __init__(self, period: int = 20, std_dev: int = 2):
        self.period = period
        self.std_dev = std_dev
    
    def calculate(self, data: pd.DataFrame) -> Dict:
        """
        Calculate Bollinger Bands
        
        Args:
            data: DataFrame with 'Close' column
        
        Returns:
            Dictionary with bands and signals
        """
        if len(data) < self.period:
            return {
                'upper': None,
                'middle': None,
                'lower': None,
                'signal': 'HOLD',
                'reason': f'Insufficient data (need {self.period} bars)'
            }
        
        # Calculate bands
        middle = data['Close'].rolling(window=self.period).mean()
        std = data['Close'].rolling(window=self.period).std()
        upper = middle + (std * self.std_dev)
        lower = middle - (std * self.std_dev)
        
        current_price = data['Close'].iloc[-1]
        current_upper = upper.iloc[-1]
        current_lower = lower.iloc[-1]
        current_middle = middle.iloc[-1]
        
        # Generate signal
        if current_price <= current_lower:
            signal = 'BUY'
            reason = f'Price touched lower band (oversold): {current_price:.2f} <= {current_lower:.2f}'
        elif current_price >= current_upper:
            signal = 'SELL'
            reason = f'Price touched upper band (overbought): {current_price:.2f} >= {current_upper:.2f}'
        else:
            # Check band squeeze (low volatility)
            bandwidth = (current_upper - current_lower) / current_middle
            if bandwidth < 0.05:  # Squeeze detection
                signal = 'WATCH'
                reason = f'BB Squeeze detected (low volatility) - Potential breakout soon'
            else:
                signal = 'HOLD'
                reason = f'Price within bands (normal range)'
        
        return {
            'upper': current_upper,
            'middle': current_middle,
            'lower': current_lower,
            'bandwidth': (current_upper - current_lower) / current_middle if current_middle > 0 else 0,
            'signal': signal,
            'reason': reason,
            'percent_b': (current_price - current_lower) / (current_upper - current_lower) if (current_upper - current_lower) > 0 else 0.5
        }