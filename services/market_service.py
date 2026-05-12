"""
Market data service for fetching stock and gold prices
"""
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from pathlib import Path

from utils.logger import get_logger
from config import WATCHLIST, DEFAULT_TIMEFRAME, TIMEFRAMES, DATA_DIR

logger = get_logger()

class MarketService:
    """Service untuk mengambil data pasar"""
    
    def __init__(self):
        self.cache = {}
        self.last_update = {}
    
    def fetch_data(self, symbol: str, period: str = "1mo", 
                   interval: str = DEFAULT_TIMEFRAME) -> Optional[pd.DataFrame]:
        """
        Fetch market data from Yahoo Finance
        
        Args:
            symbol: Trading symbol (e.g., 'BBCA.JK', 'GC=F')
            period: Data period (1d, 5d, 1mo, 3mo, etc.)
            interval: Data interval (1m, 5m, 1h, 1d)
        
        Returns:
            DataFrame with OHLCV data or None if error
        """
        try:
            logger.info(f"Fetching data for {symbol} with interval {interval}")
            
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval=interval)
            
            if data.empty:
                logger.warning(f"No data returned for {symbol}")
                return None
            
            # Standardize column names
            data.columns = [col.capitalize() for col in data.columns]
            
            # Add symbol column
            data['Symbol'] = symbol
            
            # Cache data
            self.cache[symbol] = data
            self.last_update[symbol] = datetime.now()
            
            logger.info(f"Successfully fetched {len(data)} rows for {symbol}")
            return data
            
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {str(e)}")
            return None
    
    def fetch_multiple_assets(self, symbols: List[str], 
                              interval: str = DEFAULT_TIMEFRAME) -> Dict[str, pd.DataFrame]:
        """
        Fetch data for multiple assets
        
        Args:
            symbols: List of symbols to fetch
            interval: Data interval
        
        Returns:
            Dictionary of symbol -> DataFrame
        """
        results = {}
        
        for symbol in symbols:
            data = self.fetch_data(symbol, interval=interval)
            if data is not None:
                results[symbol] = data
        
        return results
    
    def get_all_symbols(self) -> List[str]:
        """Get all symbols from watchlist"""
        symbols = []
        symbols.extend(WATCHLIST['stocks'].keys())
        symbols.extend(WATCHLIST['gold'].keys())
        return symbols
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current price for a symbol"""
        data = self.cache.get(symbol)
        if data is not None and not data.empty:
            return data['Close'].iloc[-1]
        return None
    
    def save_to_csv(self, symbol: str, data: pd.DataFrame):
        """Save data to CSV file"""
        filename = DATA_DIR / f"{symbol.replace('.', '_')}_data.csv"
        data.to_csv(filename)
        logger.info(f"Saved data for {symbol} to {filename}")