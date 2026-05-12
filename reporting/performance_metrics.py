"""
Advanced performance metrics calculation
"""
import pandas as pd
import numpy as np
from typing import List, Dict
from datetime import datetime, timedelta

class PerformanceMetrics:
    """Calculate advanced trading performance metrics"""
    
    @staticmethod
    def calculate_sharpe_ratio(returns: List[float], risk_free_rate: float = 0.02) -> float:
        """Calculate Sharpe Ratio (risk-adjusted return)"""
        if len(returns) < 2:
            return 0
        
        returns_array = np.array(returns)
        excess_returns = returns_array - (risk_free_rate / 252)  # Daily
        sharpe = np.sqrt(252) * (np.mean(excess_returns) / np.std(excess_returns)) if np.std(excess_returns) > 0 else 0
        return sharpe
    
    @staticmethod
    def calculate_max_drawdown(equity_curve: List[float]) -> Dict:
        """Calculate maximum drawdown and duration"""
        equity = np.array(equity_curve)
        running_max = np.maximum.accumulate(equity)
        drawdown = (equity - running_max) / running_max
        max_dd = np.min(drawdown)
        max_dd_duration = 0
        current_duration = 0
        
        for dd in drawdown:
            if dd < 0:
                current_duration += 1
            else:
                max_dd_duration = max(max_dd_duration, current_duration)
                current_duration = 0
        
        return {
            'max_drawdown': abs(max_dd * 100),
            'max_drawdown_duration': max_dd_duration,
            'max_drawdown_value': abs(np.min(drawdown))
        }
    
    @staticmethod
    def calculate_win_rate(trades: List[Dict]) -> Dict:
        """Calculate win rate statistics"""
        if not trades:
            return {'win_rate': 0, 'winning_trades': 0, 'losing_trades': 0}
        
        winning = [t for t in trades if t.get('pnl', 0) > 0]
        losing = [t for t in trades if t.get('pnl', 0) < 0]
        
        avg_win = np.mean([t['pnl'] for t in winning]) if winning else 0
        avg_loss = np.mean([t['pnl'] for t in losing]) if losing else 0
        
        return {
            'win_rate': (len(winning) / len(trades)) * 100,
            'winning_trades': len(winning),
            'losing_trades': len(losing),
            'avg_win': avg_win,
            'avg_loss': abs(avg_loss),
            'profit_factor': abs(avg_win / avg_loss) if avg_loss != 0 else 0
        }
    
    @staticmethod
    def calculate_calmar_ratio(total_return: float, max_drawdown: float) -> float:
        """Calculate Calmar Ratio (return vs drawdown)"""
        if max_drawdown == 0:
            return 0
        return total_return / max_drawdown
    
    @staticmethod
    def generate_report(trades: List[Dict], equity_curve: List[float]) -> Dict:
        """Generate complete performance report"""
        if not trades:
            return {'error': 'No trades data'}
        
        returns = [t.get('pnl_percent', 0) for t in trades if 'pnl_percent' in t]
        pnls = [t.get('pnl', 0) for t in trades]
        
        win_rate_data = PerformanceMetrics.calculate_win_rate(trades)
        drawdown_data = PerformanceMetrics.calculate_max_drawdown(equity_curve)
        
        total_pnl = sum(pnls)
        total_return = (total_pnl / equity_curve[0]) * 100 if equity_curve else 0
        
        report = {
            'total_trades': len(trades),
            'total_pnl': total_pnl,
            'total_return_percent': total_return,
            'win_rate': win_rate_data['win_rate'],
            'winning_trades': win_rate_data['winning_trades'],
            'losing_trades': win_rate_data['losing_trades'],
            'avg_win': win_rate_data['avg_win'],
            'avg_loss': win_rate_data['avg_loss'],
            'profit_factor': win_rate_data['profit_factor'],
            'max_drawdown': drawdown_data['max_drawdown'],
            'max_drawdown_duration': drawdown_data['max_drawdown_duration'],
            'sharpe_ratio': PerformanceMetrics.calculate_sharpe_ratio(returns),
            'calmar_ratio': PerformanceMetrics.calculate_calmar_ratio(total_return, drawdown_data['max_drawdown'])
        }
        
        return report