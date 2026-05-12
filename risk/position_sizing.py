"""
Position sizing calculator based on risk
"""
from typing import Dict, Any
import math

class PositionSizing:
    """
    Calculate optimal position size based on:
    - Kelly Criterion
    - Fixed percentage
    - Risk-based sizing
    """
    
    def __init__(self):
        self.method = 'risk_based'  # 'kelly', 'fixed', 'risk_based'
        self.fixed_percentage = 0.10  # 10% per trade
        self.max_risk_per_trade = 0.02  # 2% risk per trade
        self.max_position_pct = 0.20  # 20% max position
    
    def calculate_size(self, portfolio_value: float, entry_price: float,
                       stop_loss_price: float, win_rate: float = 0.5,
                       avg_win_loss_ratio: float = 2.0) -> Dict:
        """
        Calculate position size using selected method
        
        Args:
            portfolio_value: Total portfolio value
            entry_price: Entry price
            stop_loss_price: Stop loss price
            win_rate: Historical win rate (0-1)
            avg_win_loss_ratio: Average win / average loss
        
        Returns:
            Dictionary with quantity and risk metrics
        """
        if self.method == 'kelly':
            return self._kelly_criterion(portfolio_value, win_rate, avg_win_loss_ratio, entry_price)
        elif self.method == 'fixed':
            return self._fixed_percentage(portfolio_value, entry_price)
        else:  # risk_based
            return self._risk_based(portfolio_value, entry_price, stop_loss_price)
    
    def _risk_based(self, portfolio_value: float, entry_price: float, 
                    stop_loss_price: float) -> Dict:
        """
        Risk-based position sizing
        Risk amount = max_risk_per_trade * portfolio_value
        Quantity = risk_amount / (entry_price - stop_loss_price)
        """
        risk_amount = self.max_risk_per_trade * portfolio_value
        risk_per_share = abs(entry_price - stop_loss_price)
        
        if risk_per_share <= 0:
            quantity = 0
        else:
            quantity = int(risk_amount / risk_per_share)
        
        # Adjust to lot size (100 shares for IDX)
        quantity = (quantity // 100) * 100
        
        # Check max position limit
        max_quantity = int((self.max_position_pct * portfolio_value) / entry_price)
        quantity = min(quantity, max_quantity)
        
        position_value = quantity * entry_price
        position_pct = position_value / portfolio_value if portfolio_value > 0 else 0
        
        return {
            'quantity': quantity,
            'position_value': position_value,
            'position_pct': position_pct,
            'risk_amount': risk_amount,
            'risk_per_share': risk_per_share,
            'risk_pct': self.max_risk_per_trade,
            'method': 'risk_based'
        }
    
    def _fixed_percentage(self, portfolio_value: float, entry_price: float) -> Dict:
        """Fixed percentage position sizing"""
        position_value = portfolio_value * self.fixed_percentage
        quantity = int(position_value / entry_price)
        quantity = (quantity // 100) * 100
        
        return {
            'quantity': quantity,
            'position_value': position_value,
            'position_pct': self.fixed_percentage,
            'risk_amount': position_value * 0.02,  # Assume 2% risk
            'method': 'fixed'
        }
    
    def _kelly_criterion(self, portfolio_value: float, win_rate: float,
                          avg_win_loss_ratio: float, entry_price: float) -> Dict:
        """
        Kelly Criterion formula:
        f* = (p * b - q) / b
        where:
        p = probability of winning
        q = probability of losing (1-p)
        b = average win / average loss
        """
        if avg_win_loss_ratio <= 0:
            return self._fixed_percentage(portfolio_value, entry_price)
        
        # Kelly formula
        kelly_pct = (win_rate * avg_win_loss_ratio - (1 - win_rate)) / avg_win_loss_ratio
        
        # Use half-Kelly for safety
        kelly_pct = max(0, min(kelly_pct, self.max_position_pct)) * 0.5
        
        position_value = portfolio_value * kelly_pct
        quantity = int(position_value / entry_price)
        quantity = (quantity // 100) * 100
        
        return {
            'quantity': quantity,
            'position_value': position_value,
            'position_pct': kelly_pct,
            'kelly_pct': kelly_pct,
            'method': 'kelly'
        }