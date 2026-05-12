"""
Helper functions untuk trading bot
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List

def safe_float_convert(value: Any, default: float = 0.0) -> float:
    """Safely convert value to float"""
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def calculate_pnl(entry_price: float, exit_price: float, 
                  quantity: float, is_long: bool = True) -> float:
    """Calculate profit/loss from trade"""
    if is_long:
        return (exit_price - entry_price) * quantity
    else:
        return (entry_price - exit_price) * quantity

def format_currency(value: float, currency: str = "IDR") -> str:
    """Format currency with proper separator"""
    if currency == "IDR":
        return f"Rp {value:,.0f}"
    else:
        return f"${value:,.2f}"

def get_signal_emoji(signal: str) -> str:
    """Get emoji for signal type"""
    emoji_map = {
        "BUY": "🟢 BUY",
        "SELL": "🔴 SELL", 
        "HOLD": "🟡 HOLD",
        "STRONG_BUY": "🔥 STRONG BUY",
        "STRONG_SELL": "⚠️ STRONG SELL"
    }
    return emoji_map.get(signal.upper(), "⚪ HOLD")

def calculate_ranking(assets_data: Dict[str, Dict]) -> pd.DataFrame:
    """Rank assets based on RSI"""
    rankings = []
    for symbol, data in assets_data.items():
        if data and 'indicators' in data:
            rsi = data['indicators'].get('rsi', 50)
            rankings.append({
                'Symbol': symbol,
                'RSI': rsi,
                'Signal': data.get('signal', 'HOLD'),
                'Current Price': data.get('current_price', 0)
            })
    
    df = pd.DataFrame(rankings)
    if not df.empty:
        # Sort by RSI (oversold first)
        df['RSI_Distance'] = np.abs(df['RSI'] - 50)
        df = df.sort_values('RSI')
    
    return df