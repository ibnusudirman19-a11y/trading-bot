"""
Volume Analysis Indicator
Menganalisa volume untuk konfirmasi sinyal
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple

class VolumeAnalyzer:
    """
    Volume analysis untuk konfirmasi pergerakan harga
    - Volume spike detection
    - Volume trend confirmation
    - OBV (On Balance Volume)
    """
    
    def __init__(self, volume_ma_period: int = 20):
        self.volume_ma_period = volume_ma_period
    
    def calculate(self, data: pd.DataFrame) -> Dict:
        """
        Analyze volume patterns
        
        Args:
            data: DataFrame with 'Volume' and 'Close' columns
        
        Returns:
            Volume analysis results
        """
        if len(data) < self.volume_ma_period:
            return {
                'signal': 'HOLD',
                'reason': f'Insufficient data (need {self.volume_ma_period} bars)'
            }
        
        current_volume = data['Volume'].iloc[-1]
        avg_volume = data['Volume'].rolling(window=self.volume_ma_period).mean().iloc[-1]
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
        
        # Price movement
        price_change = (data['Close'].iloc[-1] - data['Close'].iloc[-2]) / data['Close'].iloc[-2] if len(data) > 1 else 0
        
        # OBV (On Balance Volume)
        obv = self._calculate_obv(data)
        obv_trend = self._get_obv_trend(obv)
        
        # Volume signal
        signal = 'HOLD'
        reason = ''
        confidence_boost = 0
        
        # Volume spike detection
        if volume_ratio > 2.0:  # Volume 2x rata-rata
            if price_change > 0.02:  # Price naik dengan volume besar
                signal = 'BUY'
                reason = f'Volume spike ({volume_ratio:.1f}x avg) with price increase - Strong buying pressure'
                confidence_boost = 0.3
            elif price_change < -0.02:  # Price turun dengan volume besar
                signal = 'SELL'
                reason = f'Volume spike ({volume_ratio:.1f}x avg) with price decrease - Strong selling pressure'
                confidence_boost = 0.3
            else:
                signal = 'WATCH'
                reason = f'Volume spike but price stable - Watch for breakout'
        
        # OBV confirmation
        elif obv_trend == 'UP' and price_change > 0:
            signal = 'BUY'
            reason = f'OBV confirms uptrend - Accumulation detected'
            confidence_boost = 0.2
        elif obv_trend == 'DOWN' and price_change < 0:
            signal = 'SELL'
            reason = f'OBV confirms downtrend - Distribution detected'
            confidence_boost = 0.2
        
        return {
            'current_volume': current_volume,
            'avg_volume': avg_volume,
            'volume_ratio': volume_ratio,
            'price_change': price_change,
            'obv': obv.iloc[-1] if not obv.empty else 0,
            'obv_trend': obv_trend,
            'signal': signal,
            'reason': reason,
            'confidence_boost': confidence_boost
        }
    
    def _calculate_obv(self, data: pd.DataFrame) -> pd.Series:
        """Calculate On Balance Volume"""
        obv = [0]
        for i in range(1, len(data)):
            if data['Close'].iloc[i] > data['Close'].iloc[i-1]:
                obv.append(obv[-1] + data['Volume'].iloc[i])
            elif data['Close'].iloc[i] < data['Close'].iloc[i-1]:
                obv.append(obv[-1] - data['Volume'].iloc[i])
            else:
                obv.append(obv[-1])
        
        return pd.Series(obv, index=data.index)
    
    def _get_obv_trend(self, obv: pd.Series) -> str:
        """Determine OBV trend"""
        if len(obv) < 10:
            return 'NEUTRAL'
        
        # Compare recent OBV trend
        recent_obv = obv.iloc[-10:].values
        slope = (recent_obv[-1] - recent_obv[0]) / len(recent_obv)
        
        if slope > 0:
            return 'UP'
        elif slope < 0:
            return 'DOWN'
        else:
            return 'NEUTRAL'