"""
Base strategy class untuk semua indikator teknikal
"""
from abc import ABC, abstractmethod
import pandas as pd
from typing import Dict, Any, Tuple

class BaseStrategy(ABC):
    """Base class untuk semua trading strategy"""
    
    def __init__(self, name: str):
        self.name = name
        self.last_signal = "HOLD"
        
    @abstractmethod
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze data and return indicators
        
        Args:
            data: OHLCV dataframe
        
        Returns:
            Dictionary dengan indicators dan signal
        """
        pass
    
    def get_crossover_signal(self, fast: pd.Series, slow: pd.Series) -> str:
        """Detect crossover signals"""
        if fast.iloc[-2] <= slow.iloc[-2] and fast.iloc[-1] > slow.iloc[-1]:
            return "BUY"
        elif fast.iloc[-2] >= slow.iloc[-2] and fast.iloc[-1] < slow.iloc[-1]:
            return "SELL"
        return "HOLD"
    
    def get_combined_signal(self, signals: Dict[str, str]) -> Tuple[str, int]:
        """
        Combine multiple signals
        
        Returns:
            Tuple of (final_signal, confidence_score)
        """
        signal_weights = {
            "STRONG_BUY": 2,
            "BUY": 1,
            "HOLD": 0,
            "SELL": -1,
            "STRONG_SELL": -2
        }
        
        total_score = 0
        valid_signals = 0
        
        for signal in signals.values():
            if signal in signal_weights:
                total_score += signal_weights[signal]
                valid_signals += 1
        
        if valid_signals == 0:
            return ("HOLD", 0)
        
        avg_score = total_score / valid_signals
        
        if avg_score >= 1.5:
            return ("STRONG_BUY", abs(avg_score))
        elif avg_score >= 0.5:
            return ("BUY", abs(avg_score))
        elif avg_score <= -1.5:
            return ("STRONG_SELL", abs(avg_score))
        elif avg_score <= -0.5:
            return ("SELL", abs(avg_score))
        else:
            return ("HOLD", abs(avg_score))