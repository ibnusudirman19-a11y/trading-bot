"""
Advanced Trading Engine - The brain of the bot
"""
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from utils.logger import get_logger
from utils.decorators import timer, log_execution
from config import CONFIG, INITIAL_CAPITAL, MAX_POSITIONS, RISK_PER_TRADE

logger = get_logger()

class SignalStrength(Enum):
    """Signal strength levels"""
    ATOMIC = "💀 ATOMIC"
    EXTREME = "🔥 EXTREME"
    STRONG = "⚡ STRONG"
    MODERATE = "📊 MODERATE"
    WEAK = "💧 WEAK"
    NEUTRAL = "⚪ NEUTRAL"

@dataclass
class TradeSignal:
    """Enhanced trade signal with rich data"""
    symbol: str
    timestamp: datetime
    signal_type: str  # BUY, SELL, HOLD
    strength: SignalStrength
    confidence: float
    entry_price: float
    indicators: Dict[str, Any]
    reasons: List[str]
    risk_reward_ratio: float = 0
    suggested_sl: float = 0
    suggested_tp: float = 0
    
    def to_dict(self) -> Dict:
        return {
            'symbol': self.symbol,
            'timestamp': self.timestamp.isoformat(),
            'signal': self.signal_type,
            'strength': self.strength.value,
            'confidence': self.confidence,
            'price': self.entry_price,
            'reasons': '; '.join(self.reasons),
            'rr_ratio': self.risk_reward_ratio,
            'sl': self.suggested_sl,
            'tp': self.suggested_tp
        }

@dataclass
class Position:
    """Trading position with full details"""
    symbol: str
    side: str  # LONG, SHORT
    quantity: int
    entry_price: float
    entry_time: datetime
    current_price: float
    stop_loss: float
    take_profit: float
    pnl: float = 0
    pnl_percent: float = 0
    unrealized_pnl: float = 0
    
    def update(self, current_price: float):
        self.current_price = current_price
        self.unrealized_pnl = (current_price - self.entry_price) * self.quantity
        self.pnl_percent = ((current_price - self.entry_price) / self.entry_price) * 100

class TradingEngine:
    """
    Core trading engine managing strategy execution, positions, and risk
    """
    
    def __init__(self):
        self.positions: Dict[str, Position] = {}
        self.portfolio_value = INITIAL_CAPITAL
        self.cash = INITIAL_CAPITAL
        self.equity_curve = []
        self.trades = []
        
        # Performance metrics
        self.metrics = {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_pnl': 0,
            'max_drawdown': 0,
            'peak_value': INITIAL_CAPITAL,
            'sharpe_ratio': 0
        }
        
        logger.info(f"Trading Engine initialized with capital: Rp {self.portfolio_value:,.0f}")
    
    @log_execution
    def process_signal(self, signal: TradeSignal) -> Optional[Dict]:
        """
        Process incoming signal and execute if criteria met
        
        Returns:
            Execution result or None if not executed
        """
        logger.info(f"Processing {signal.signal_type} signal for {signal.symbol} with {signal.confidence:.1%} confidence")
        
        # Check confidence threshold
        min_confidence = CONFIG['alerts']['min_confidence']
        if signal.confidence < min_confidence:
            logger.debug(f"Signal confidence too low: {signal.confidence:.1%} < {min_confidence:.1%}")
            return None
        
        # Check position limits
        if len(self.positions) >= MAX_POSITIONS and not self._has_position(signal.symbol):
            logger.warning(f"Max positions reached ({MAX_POSITIONS})")
            return None
        
        # Execute based on signal type
        if signal.signal_type == 'BUY':
            return self._execute_buy(signal)
        elif signal.signal_type == 'SELL':
            return self._execute_sell(signal)
        
        return None
    
    def _execute_buy(self, signal: TradeSignal) -> Dict:
        """Execute buy order with position sizing"""
        
        # Calculate position size
        position_value = self.portfolio_value * self._get_position_size(signal.strength)
        quantity = int(position_value / signal.entry_price)
        
        # Adjust to lot size (100 shares for IDX)
        quantity = (quantity // 100) * 100
        
        if quantity == 0:
            return {'executed': False, 'reason': 'Quantity too small'}
        
        cost = quantity * signal.entry_price
        
        if cost > self.cash:
            return {'executed': False, 'reason': 'Insufficient cash'}
        
        # Calculate stop loss and take profit
        stop_loss = signal.suggested_sl or self._calculate_stop_loss(signal.entry_price, signal.strength)
        take_profit = signal.suggested_tp or self._calculate_take_profit(signal.entry_price, signal.strength)
        
        # Execute
        self.cash -= cost
        
        position = Position(
            symbol=signal.symbol,
            side='LONG',
            quantity=quantity,
            entry_price=signal.entry_price,
            entry_time=datetime.now(),
            current_price=signal.entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit
        )
        
        self.positions[signal.symbol] = position
        self._update_portfolio_value()
        
        result = {
            'executed': True,
            'action': 'BUY',
            'symbol': signal.symbol,
            'quantity': quantity,
            'price': signal.entry_price,
            'cost': cost,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'cash_remaining': self.cash,
            'reason': signal.reasons[0] if signal.reasons else 'Signal generated'
        }
        
        logger.info(f"✅ EXECUTED BUY: {quantity} {signal.symbol} @ {signal.entry_price:,.2f}")
        return result
    
    def _execute_sell(self, signal: TradeSignal) -> Dict:
        """Execute sell order"""
        
        if signal.symbol not in self.positions:
            return {'executed': False, 'reason': 'No position to sell'}
        
        position = self.positions[signal.symbol]
        revenue = position.quantity * signal.entry_price
        pnl = revenue - (position.quantity * position.entry_price)
        
        # Update metrics
        self.cash += revenue
        self.trades.append({
            'symbol': signal.symbol,
            'entry_price': position.entry_price,
            'exit_price': signal.entry_price,
            'quantity': position.quantity,
            'pnl': pnl,
            'pnl_percent': (pnl / (position.quantity * position.entry_price)) * 100,
            'entry_time': position.entry_time,
            'exit_time': datetime.now()
        })
        
        # Update performance metrics
        self.metrics['total_trades'] += 1
        if pnl > 0:
            self.metrics['winning_trades'] += 1
        else:
            self.metrics['losing_trades'] += 1
        self.metrics['total_pnl'] += pnl
        
        # Remove position
        del self.positions[signal.symbol]
        self._update_portfolio_value()
        
        result = {
            'executed': True,
            'action': 'SELL',
            'symbol': signal.symbol,
            'quantity': position.quantity,
            'price': signal.entry_price,
            'revenue': revenue,
            'pnl': pnl,
            'pnl_percent': (pnl / (position.quantity * position.entry_price)) * 100,
            'cash_remaining': self.cash,
            'reason': signal.reasons[0] if signal.reasons else 'Signal generated'
        }
        
        logger.info(f"✅ EXECUTED SELL: {position.quantity} {signal.symbol} | P&L: {pnl:+,.2f}")
        return result
    
    def _get_position_size(self, strength: SignalStrength) -> float:
        """Get position size based on signal strength"""
        size_map = {
            SignalStrength.ATOMIC: 0.30,
            SignalStrength.EXTREME: 0.25,
            SignalStrength.STRONG: 0.20,
            SignalStrength.MODERATE: 0.12,
            SignalStrength.WEAK: 0.05,
            SignalStrength.NEUTRAL: 0
        }
        return size_map.get(strength, 0.10)
    
    def _calculate_stop_loss(self, entry_price: float, strength: SignalStrength) -> float:
        """Calculate stop loss based on volatility"""
        # Simple ATR-like calculation (can be enhanced)
        stop_pct = {
            SignalStrength.ATOMIC: 0.08,
            SignalStrength.EXTREME: 0.06,
            SignalStrength.STRONG: 0.05,
            SignalStrength.MODERATE: 0.04,
            SignalStrength.WEAK: 0.03,
            SignalStrength.NEUTRAL: 0.02
        }
        return entry_price * (1 - stop_pct.get(strength, 0.05))
    
    def _calculate_take_profit(self, entry_price: float, strength: SignalStrength) -> float:
        """Calculate take profit with risk-reward ratio of 2:1"""
        stop_loss = self._calculate_stop_loss(entry_price, strength)
        risk = entry_price - stop_loss
        return entry_price + (risk * 2)  # 2:1 risk-reward
    
    def _update_portfolio_value(self):
        """Update portfolio value based on current prices"""
        # This would need current market prices
        pass
    
    def _has_position(self, symbol: str) -> bool:
        """Check if position exists"""
        return symbol in self.positions
    
    def get_portfolio_summary(self) -> Dict:
        """Get comprehensive portfolio summary"""
        win_rate = (self.metrics['winning_trades'] / self.metrics['total_trades'] * 100) if self.metrics['total_trades'] > 0 else 0
        
        return {
            'portfolio_value': self.portfolio_value,
            'cash': self.cash,
            'open_positions': len(self.positions),
            'total_trades': self.metrics['total_trades'],
            'winning_trades': self.metrics['winning_trades'],
            'losing_trades': self.metrics['losing_trades'],
            'win_rate': win_rate,
            'total_pnl': self.metrics['total_pnl'],
            'max_drawdown': self.metrics['max_drawdown'],
            'positions': [
                {
                    'symbol': p.symbol,
                    'quantity': p.quantity,
                    'entry_price': p.entry_price,
                    'current_price': p.current_price,
                    'unrealized_pnl': p.unrealized_pnl,
                    'pnl_percent': p.pnl_percent
                }
                for p in self.positions.values()
            ]
        }
    
    def print_summary(self):
        """Print beautiful portfolio summary"""
        summary = self.get_portfolio_summary()
        
        print("\n" + "="*70)
        print("📊 PORTFOLIO SUMMARY".center(70))
        print("="*70)
        print(f"💰 Portfolio Value: Rp {summary['portfolio_value']:,.0f}")
        print(f"💵 Cash Available: Rp {summary['cash']:,.0f}")
        print(f"📈 Open Positions: {summary['open_positions']}")
        print(f"🎯 Total Trades: {summary['total_trades']}")
        print(f"✅ Win Rate: {summary['win_rate']:.1f}% ({summary['winning_trades']}/{summary['total_trades']})")
        print(f"💸 Total P&L: Rp {summary['total_pnl']:+,.0f}")
        print(f"📉 Max Drawdown: {summary['max_drawdown']:.2f}%")
        
        if summary['positions']:
            print("\n📦 CURRENT POSITIONS:")
            print("-"*70)
            for pos in summary['positions']:
                print(f"  {pos['symbol']}: {pos['quantity']} shares")
                print(f"    Entry: Rp {pos['entry_price']:,.2f} | Current: Rp {pos['current_price']:,.2f}")
                pnl_symbol = "+" if pos['unrealized_pnl'] >= 0 else ""
                print(f"    P&L: {pnl_symbol}Rp {pos['unrealized_pnl']:,.0f} ({pos['pnl_percent']:+.2f}%)")
        
        print("="*70 + "\n")