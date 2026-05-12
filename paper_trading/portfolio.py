"""
Portfolio management untuk paper trading dengan fitur lengkap
"""
import pandas as pd
import json
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path

from utils.logger import get_logger
from config import DATA_DIR

logger = get_logger()

class Position:
    """Single position data"""
    def __init__(self, symbol: str, quantity: int, entry_price: float, entry_time: datetime):
        self.symbol = symbol
        self.quantity = quantity
        self.entry_price = entry_price
        self.entry_time = entry_time
        self.stop_loss = None
        self.take_profit = None
    
    def current_value(self, current_price: float) -> float:
        return self.quantity * current_price
    
    def unrealized_pnl(self, current_price: float) -> float:
        return (current_price - self.entry_price) * self.quantity
    
    def unrealized_pnl_percent(self, current_price: float) -> float:
        return ((current_price - self.entry_price) / self.entry_price) * 100
    
    def to_dict(self) -> Dict:
        return {
            'symbol': self.symbol,
            'quantity': self.quantity,
            'entry_price': self.entry_price,
            'entry_time': self.entry_time.isoformat(),
            'stop_loss': self.stop_loss,
            'take_profit': self.take_profit
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        pos = cls(
            data['symbol'],
            data['quantity'],
            data['entry_price'],
            datetime.fromisoformat(data['entry_time'])
        )
        pos.stop_loss = data.get('stop_loss')
        pos.take_profit = data.get('take_profit')
        return pos

class PaperPortfolio:
    """Full-featured paper trading portfolio"""
    
    def __init__(self, initial_capital: float = 10_000_000):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions: Dict[str, Position] = {}
        self.trades = []
        self.equity_curve = []
        
        # File paths
        self.portfolio_file = DATA_DIR / "paper_portfolio.json"
        self.trades_file = DATA_DIR / "paper_trades.csv"
        self.equity_file = DATA_DIR / "paper_equity.csv"
        
        self._load()
    
    def _load(self):
        """Load portfolio state"""
        try:
            if self.portfolio_file.exists():
                with open(self.portfolio_file, 'r') as f:
                    data = json.load(f)
                    self.cash = data.get('cash', self.initial_capital)
                    self.trades = data.get('trades', [])
                    self.positions = {
                        sym: Position.from_dict(pos_data)
                        for sym, pos_data in data.get('positions', {}).items()
                    }
                    logger.info(f"Loaded paper portfolio: Cash Rp {self.cash:,.0f}")
        except Exception as e:
            logger.error(f"Error loading portfolio: {str(e)}")
    
    def _save(self):
        """Save portfolio state"""
        try:
            data = {
                'cash': self.cash,
                'positions': {sym: pos.to_dict() for sym, pos in self.positions.items()},
                'trades': self.trades,
                'last_update': datetime.now().isoformat()
            }
            with open(self.portfolio_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving portfolio: {str(e)}")
    
    def buy(self, symbol: str, price: float, quantity: int, 
            stop_loss: float = None, take_profit: float = None,
            reason: str = "") -> bool:
        """Execute buy order"""
        cost = price * quantity
        
        if cost > self.cash:
            logger.warning(f"Insufficient cash: Need Rp {cost:,.0f}, Have Rp {self.cash:,.0f}")
            return False
        
        self.cash -= cost
        
        if symbol in self.positions:
            # Average down
            old_pos = self.positions[symbol]
            new_qty = old_pos.quantity + quantity
            new_avg_price = ((old_pos.entry_price * old_pos.quantity) + cost) / new_qty
            self.positions[symbol] = Position(symbol, new_qty, new_avg_price, datetime.now())
            self.positions[symbol].stop_loss = stop_loss
            self.positions[symbol].take_profit = take_profit
        else:
            new_pos = Position(symbol, quantity, price, datetime.now())
            new_pos.stop_loss = stop_loss
            new_pos.take_profit = take_profit
            self.positions[symbol] = new_pos
        
        self._record_trade('BUY', symbol, price, quantity, cost, reason)
        self._save()
        
        logger.info(f"✅ BUY {quantity} {symbol} @ {price:,.2f} | Cost: {cost:,.2f}")
        return True
    
    def sell(self, symbol: str, price: float, quantity: Optional[int] = None, reason: str = "") -> float:
        """Execute sell order"""
        if symbol not in self.positions:
            logger.warning(f"No position for {symbol}")
            return 0.0
        
        pos = self.positions[symbol]
        qty_to_sell = quantity if quantity else pos.quantity
        
        if qty_to_sell > pos.quantity:
            qty_to_sell = pos.quantity
        
        revenue = price * qty_to_sell
        pnl = (price - pos.entry_price) * qty_to_sell
        
        self.cash += revenue
        
        if qty_to_sell == pos.quantity:
            del self.positions[symbol]
        else:
            pos.quantity -= qty_to_sell
        
        self._record_trade('SELL', symbol, price, qty_to_sell, revenue, reason, pnl)
        self._save()
        
        logger.info(f"✅ SELL {qty_to_sell} {symbol} @ {price:,.2f} | P&L: {pnl:+,.2f}")
        return pnl
    
    def _record_trade(self, trade_type: str, symbol: str, price: float, 
                      quantity: int, amount: float, reason: str, pnl: float = None):
        """Record trade to history"""
        trade = {
            'timestamp': datetime.now(),
            'type': trade_type,
            'symbol': symbol,
            'price': price,
            'quantity': quantity,
            'amount': amount,
            'cash_remaining': self.cash,
            'reason': reason
        }
        if pnl is not None:
            trade['pnl'] = pnl
        
        self.trades.append(trade)
        
        # Save to CSV
        df = pd.DataFrame([trade])
        if self.trades_file.exists():
            existing = pd.read_csv(self.trades_file)
            df = pd.concat([existing, df], ignore_index=True)
        df.to_csv(self.trades_file, index=False)
    
    def get_portfolio_value(self, current_prices: Dict[str, float]) -> float:
        """Calculate total portfolio value"""
        total = self.cash
        for symbol, pos in self.positions.items():
            if symbol in current_prices:
                total += pos.current_value(current_prices[symbol])
        return total
    
    def get_performance_metrics(self, current_prices: Dict[str, float]) -> Dict:
        """Calculate performance metrics"""
        current_value = self.get_portfolio_value(current_prices)
        total_return = ((current_value - self.initial_capital) / self.initial_capital) * 100
        
        # Trade statistics
        winning_trades = [t for t in self.trades if t.get('type') == 'SELL' and t.get('pnl', 0) > 0]
        losing_trades = [t for t in self.trades if t.get('type') == 'SELL' and t.get('pnl', 0) < 0]
        
        total_pnl = sum(t.get('pnl', 0) for t in self.trades if t.get('type') == 'SELL')
        
        return {
            'initial_capital': self.initial_capital,
            'current_value': current_value,
            'total_return': total_return,
            'total_pnl': total_pnl,
            'total_trades': len(winning_trades) + len(losing_trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': (len(winning_trades) / (len(winning_trades) + len(losing_trades)) * 100) if (len(winning_trades) + len(losing_trades)) > 0 else 0,
            'avg_win': sum(t.get('pnl', 0) for t in winning_trades) / len(winning_trades) if winning_trades else 0,
            'avg_loss': sum(t.get('pnl', 0) for t in losing_trades) / len(losing_trades) if losing_trades else 0
        }