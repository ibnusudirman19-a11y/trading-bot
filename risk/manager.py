"""
Main Risk Management System
"""
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from collections import deque

from utils.logger import get_logger

logger = get_logger()

class RiskManager:
    """
    Comprehensive risk management
    - Position limits
    - Drawdown control
    - Daily loss limits
    - Correlation checks
    """
    
    def __init__(self):
        # Position limits
        self.max_position_size_pct = 0.20  # Max 20% per position
        self.max_portfolio_risk_pct = 0.50  # Max 50% total risk
        self.max_correlation_risk = 0.30   # Max 30% in correlated assets
        
        # Loss limits
        self.daily_loss_limit_pct = 0.05    # 5% max daily loss
        self.weekly_loss_limit_pct = 0.10   # 10% max weekly loss
        self.monthly_loss_limit_pct = 0.20  # 20% max monthly loss
        self.max_drawdown_pct = 0.25        # 25% max drawdown
        
        # Trade limits
        self.max_trades_per_day = 20
        self.min_time_between_trades = 60  # seconds
        
        # Tracking
        self.daily_pnl = 0
        self.weekly_pnl = 0
        self.monthly_pnl = 0
        self.peak_portfolio_value = 0
        self.current_drawdown = 0
        self.trades_today = 0
        self.last_trade_time = None
        
        # For correlation tracking
        self.correlation_matrix = {}
        
        # Reset timestamps
        self.last_daily_reset = datetime.now()
        self.last_weekly_reset = datetime.now()
        self.last_monthly_reset = datetime.now()
    
    def check_risk_limits(self, portfolio_value: float, 
                          proposed_value: float,
                          symbol: str = None,
                          correlated_symbols: list = None) -> Dict:
        """
        Check all risk limits before trade
        
        Returns:
            Dictionary with 'allowed' and 'reason'
        """
        # Update tracking
        self._update_limits(portfolio_value)
        
        # Check drawdown
        if portfolio_value > self.peak_portfolio_value:
            self.peak_portfolio_value = portfolio_value
        else:
            self.current_drawdown = (self.peak_portfolio_value - portfolio_value) / self.peak_portfolio_value
            
            if self.current_drawdown > self.max_drawdown_pct:
                return {
                    'allowed': False,
                    'reason': f"Max drawdown exceeded: {self.current_drawdown:.1%} > {self.max_drawdown_pct:.1%}"
                }
        
        # Check daily loss
        daily_loss_pct = abs(self.daily_pnl) / portfolio_value if portfolio_value > 0 else 0
        if daily_loss_pct > self.daily_loss_limit_pct:
            return {
                'allowed': False,
                'reason': f"Daily loss limit reached: {daily_loss_pct:.1%} > {self.daily_loss_limit_pct:.1%}"
            }
        
        # Check weekly loss
        weekly_loss_pct = abs(self.weekly_pnl) / portfolio_value if portfolio_value > 0 else 0
        if weekly_loss_pct > self.weekly_loss_limit_pct:
            return {
                'allowed': False,
                'reason': f"Weekly loss limit reached: {weekly_loss_pct:.1%} > {self.weekly_loss_limit_pct:.1%}"
            }
        
        # Check trade frequency
        if self.trades_today >= self.max_trades_per_day:
            return {
                'allowed': False,
                'reason': f"Max trades per day reached: {self.trades_today}/{self.max_trades_per_day}"
            }
        
        if self.last_trade_time:
            time_since_last = (datetime.now() - self.last_trade_time).total_seconds()
            if time_since_last < self.min_time_between_trades:
                return {
                    'allowed': False,
                    'reason': f"Min time between trades: {time_since_last:.0f}s < {self.min_time_between_trades}s"
                }
        
        # Check position size
        position_size_pct = proposed_value / portfolio_value if portfolio_value > 0 else 0
        if position_size_pct > self.max_position_size_pct:
            return {
                'allowed': False,
                'reason': f"Position size too large: {position_size_pct:.1%} > {self.max_position_size_pct:.1%}"
            }
        
        # Check correlation risk (if symbols provided)
        if correlated_symbols and len(correlated_symbols) > 0:
            # Simple correlation check - can be expanded
            if len(correlated_symbols) > 3:
                return {
                    'allowed': False,
                    'reason': f"Too many correlated positions: {len(correlated_symbols)}"
                }
        
        return {'allowed': True, 'reason': 'All risk checks passed'}
    
    def record_trade(self, pnl: float, portfolio_value: float):
        """Record trade for risk tracking"""
        self.daily_pnl += pnl
        self.weekly_pnl += pnl
        self.monthly_pnl += pnl
        self.trades_today += 1
        self.last_trade_time = datetime.now()
        
        # Log if significant loss
        if pnl < -portfolio_value * 0.02:
            logger.warning(f"Significant loss recorded: {pnl:,.2f} ({pnl/portfolio_value:.2%})")
    
    def _update_limits(self, portfolio_value: float):
        """Update time-based limits"""
        now = datetime.now()
        
        # Daily reset
        if now.date() != self.last_daily_reset.date():
            self.daily_pnl = 0
            self.trades_today = 0
            self.last_daily_reset = now
            logger.info("Daily risk limits reset")
        
        # Weekly reset (Monday)
        if now.weekday() == 0 and now.date() != self.last_weekly_reset.date():
            self.weekly_pnl = 0
            self.last_weekly_reset = now
            logger.info("Weekly risk limits reset")
        
        # Monthly reset
        if now.month != self.last_monthly_reset.month:
            self.monthly_pnl = 0
            self.last_monthly_reset = now
            logger.info("Monthly risk limits reset")
    
    def get_risk_summary(self, portfolio_value: float) -> Dict:
        """Get current risk metrics summary"""
        daily_loss_pct = abs(self.daily_pnl) / portfolio_value if portfolio_value > 0 else 0
        weekly_loss_pct = abs(self.weekly_pnl) / portfolio_value if portfolio_value > 0 else 0
        
        return {
            'daily_pnl': self.daily_pnl,
            'weekly_pnl': self.weekly_pnl,
            'monthly_pnl': self.monthly_pnl,
            'daily_loss_pct': daily_loss_pct,
            'weekly_loss_pct': weekly_loss_pct,
            'max_daily_loss_pct': self.daily_loss_limit_pct,
            'current_drawdown': self.current_drawdown,
            'max_drawdown': self.max_drawdown_pct,
            'trades_today': self.trades_today,
            'max_trades_per_day': self.max_trades_per_day,
            'within_limits': daily_loss_pct < self.daily_loss_limit_pct and 
                           self.current_drawdown < self.max_drawdown_pct and
                           self.trades_today < self.max_trades_per_day
        }