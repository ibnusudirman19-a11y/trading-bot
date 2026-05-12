"""
Support & Resistance Level Detector
Mendeteksi level harga penting secara otomatis
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
from scipy.signal import argrelextrema

class SupportResistance:
    """
    Deteksi support dan resistance menggunakan pivot points
    dan cluster analysis
    """
    
    def __init__(self, lookback: int = 100, order: int = 5):
        self.lookback = lookback
        self.order = order  # Jarak antara pivot points
    
    def find_pivots(self, data: pd.DataFrame) -> Tuple[List[float], List[float]]:
        """
        Find pivot highs and lows
        
        Args:
            data: DataFrame with 'High' and 'Low' columns
        
        Returns:
            (support_levels, resistance_levels)
        """
        if len(data) < self.order * 2:
            return [], []
        
        # Find local maxima (resistance)
        highs = data['High'].values
        resistance_idx = argrelextrema(highs, np.greater, order=self.order)[0]
        resistance_levels = highs[resistance_idx].tolist()
        
        # Find local minima (support)
        lows = data['Low'].values
        support_idx = argrelextrema(lows, np.less, order=self.order)[0]
        support_levels = lows[support_idx].tolist()
        
        # Cluster nearby levels (within 1%)
        resistance_levels = self._cluster_levels(resistance_levels)
        support_levels = self._cluster_levels(support_levels)
        
        return support_levels, resistance_levels
    
    def _cluster_levels(self, levels: List[float], tolerance: float = 0.01) -> List[float]:
        """
        Cluster nearby price levels
        
        Args:
            levels: List of price levels
            tolerance: 1% tolerance by default
        
        Returns:
            Clustered unique levels
        """
        if not levels:
            return []
        
        levels = sorted(levels)
        clustered = []
        current_cluster = [levels[0]]
        
        for level in levels[1:]:
            if (level - current_cluster[-1]) / current_cluster[-1] <= tolerance:
                current_cluster.append(level)
            else:
                clustered.append(np.mean(current_cluster))
                current_cluster = [level]
        
        clustered.append(np.mean(current_cluster))
        return clustered
    
    def get_signal(self, current_price: float, support: List[float], resistance: List[float]) -> Dict:
        """
        Generate signal based on proximity to S/R levels
        
        Args:
            current_price: Current market price
            support: List of support levels
            resistance: List of resistance levels
        
        Returns:
            Signal dictionary
        """
        # Find nearest support and resistance
        nearest_support = None
        nearest_resistance = None
        support_distance = float('inf')
        resistance_distance = float('inf')
        
        for sup in support:
            distance = (current_price - sup) / current_price
            if 0 < distance < support_distance:
                support_distance = distance
                nearest_support = sup
        
        for res in resistance:
            distance = (res - current_price) / current_price
            if 0 < distance < resistance_distance:
                resistance_distance = distance
                nearest_resistance = res
        
        # Generate signal
        signal = 'HOLD'
        reason = ''
        
        if nearest_support and support_distance < 0.02:  # Within 2% of support
            signal = 'BUY'
            reason = f'Price near support level: {nearest_support:.2f} (distance: {support_distance:.2%})'
        elif nearest_resistance and resistance_distance < 0.02:  # Within 2% of resistance
            signal = 'SELL'
            reason = f'Price near resistance level: {nearest_resistance:.2f} (distance: {resistance_distance:.2%})'
        
        return {
            'support_levels': support,
            'resistance_levels': resistance,
            'nearest_support': nearest_support,
            'nearest_resistance': nearest_resistance,
            'signal': signal,
            'reason': reason,
            'support_distance': support_distance if support_distance != float('inf') else None,
            'resistance_distance': resistance_distance if resistance_distance != float('inf') else None
        }
    
    def analyze(self, data: pd.DataFrame) -> Dict:
        """Complete analysis with pivots and signal"""
        supports, resistances = self.find_pivots(data)
        current_price = data['Close'].iloc[-1]
        signal_data = self.get_signal(current_price, supports, resistances)
        
        return {
            'support_levels': supports[:5],  # Top 5 supports
            'resistance_levels': resistances[:5],  # Top 5 resistances
            'current_price': current_price,
            'signal': signal_data['signal'],
            'reason': signal_data['reason'],
            'nearest_support': signal_data['nearest_support'],
            'nearest_resistance': signal_data['nearest_resistance']
        }