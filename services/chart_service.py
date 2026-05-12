"""
Chart generation service
"""
import matplotlib.pyplot as plt
import mplfinance as mpf
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path

from utils.logger import get_logger
from config import CHARTS_DIR

logger = get_logger()

class ChartService:
    """Service untuk generate chart"""
    
    def __init__(self):
        self.charts_dir = CHARTS_DIR
        # Set style
        plt.style.use('dark_background')
    
    def create_candlestick_chart(self, data: pd.DataFrame, symbol: str, 
                                  indicators: dict = None) -> Path:
        """
        Create candlestick chart with indicators
        
        Args:
            data: OHLCV DataFrame
            symbol: Asset symbol
            indicators: Dictionary dengan indicator values
        
        Returns:
            Path to saved chart image
        """
        try:
            # Prepare data for mplfinance
            data.index = pd.DatetimeIndex(data.index)
            data.columns = ['Open', 'High', 'Low', 'Close', 'Volume', 'Dividends', 
                           'Stock Splits', 'Symbol'] if 'Symbol' in data.columns else \
                           ['Open', 'High', 'Low', 'Close', 'Volume']
            
            # Prepare additional plots
            add_plots = []
            
            # Add EMAs if available
            if indicators and 'ema_fast' in indicators and indicators['ema_fast']:
                ema_fast_line = mpf.make_addplot(
                    pd.Series([indicators['ema_fast']] * len(data), index=data.index),
                    color='cyan',
                    width=0.5,
                    panel=0
                )
                add_plots.append(ema_fast_line)
            
            if indicators and 'ema_slow' in indicators and indicators['ema_slow']:
                ema_slow_line = mpf.make_addplot(
                    pd.Series([indicators['ema_slow']] * len(data), index=data.index),
                    color='orange',
                    width=0.5,
                    panel=0
                )
                add_plots.append(ema_slow_line)
            
            # Create chart
            fig, axes = mpf.plot(
                data,
                type='candle',
                style='charles',
                title=f'{symbol} - Price Chart',
                ylabel='Price',
                volume=True,
                addplot=add_plots if add_plots else None,
                figsize=(12, 8),
                returnfig=True
            )
            
            # Save chart
            filename = self.charts_dir / f"{symbol.replace('.', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            plt.savefig(filename, dpi=150, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Chart saved to {filename}")
            return filename
            
        except Exception as e:
            logger.error(f"Error creating chart for {symbol}: {str(e)}")
            return None
    
    def create_indicators_chart(self, data: pd.DataFrame, symbol: str, 
                                 rsi_values: pd.Series = None,
                                 macd_values: dict = None) -> Path:
        """
        Create multi-panel chart with multiple indicators
        
        Args:
            data: OHLCV DataFrame
            symbol: Asset symbol
            rsi_values: RSI values
            macd_values: MACD values dictionary
        
        Returns:
            Path to saved chart
        """
        try:
            fig, axes = plt.subplots(3, 1, figsize=(14, 10), sharex=True)
            
            # Price chart
            axes[0].plot(data.index, data['Close'], label='Close Price', color='white', linewidth=1)
            axes[0].set_title(f'{symbol} - Price and Indicators', fontsize=14)
            axes[0].set_ylabel('Price')
            axes[0].legend()
            axes[0].grid(True, alpha=0.3)
            
            # RSI chart
            if rsi_values is not None:
                axes[1].plot(data.index, rsi_values, label='RSI', color='cyan', linewidth=1)
                axes[1].axhline(y=70, color='red', linestyle='--', alpha=0.5, label='Overbought (70)')
                axes[1].axhline(y=30, color='green', linestyle='--', alpha=0.5, label='Oversold (30)')
                axes[1].fill_between(data.index, 30, 70, alpha=0.1, color='gray')
                axes[1].set_ylabel('RSI')
                axes[1].set_ylim(0, 100)
                axes[1].legend()
                axes[1].grid(True, alpha=0.3)
            
            # MACD chart
            if macd_values:
                axes[2].plot(data.index, macd_values['macd'], label='MACD', color='white', linewidth=1)
                axes[2].plot(data.index, macd_values['signal'], label='Signal', color='yellow', linewidth=1)
                
                # Histogram
                colors = ['green' if val >= 0 else 'red' for val in macd_values['histogram']]
                axes[2].bar(data.index, macd_values['histogram'], color=colors, alpha=0.5, label='Histogram')
                
                axes[2].set_ylabel('MACD')
                axes[2].legend()
                axes[2].grid(True, alpha=0.3)
            
            plt.xlabel('Date')
            plt.tight_layout()
            
            # Save chart
            filename = self.charts_dir / f"{symbol.replace('.', '_')}_indicators_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            plt.savefig(filename, dpi=150)
            plt.close()
            
            logger.info(f"Indicators chart saved to {filename}")
            return filename
            
        except Exception as e:
            logger.error(f"Error creating indicators chart: {str(e)}")
            return None