"""
Main paper trading engine
Integrates portfolio, orders, and signal execution
"""
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List, Optional

from utils.logger import get_logger
from .portfolio import PaperPortfolio, Position
from .orders import OrderManager, OrderSide, OrderType, OrderStatus
from config import DATA_DIR

logger = get_logger()

class PaperTradingEngine:
    """Main engine untuk paper trading"""
    
    def __init__(self, initial_capital: float = 10_000_000):
        self.portfolio = PaperPortfolio(initial_capital)
        self.order_manager = OrderManager()
        
        # Configuration
        self.max_position_size = 0.20  # Max 20% per position
        self.min_quantity = 100  # 1 lot = 100 shares in IDX
        self.commission_rate = 0.0015  # 0.15% commission
        self.tax_rate = 0.001  # 0.1% tax for selling
        
        # Auto trade config
        self.auto_trade_enabled = True
        self.min_confidence = 0.6  # Min confidence to auto trade
        
        # Risk limits
        self.max_daily_loss = 0.05  # 5% max daily loss
        self.max_positions = 5  # Max 5 positions at once
        
        self.daily_pnl_start = datetime.now().date()
        self.daily_realized_pnl = 0
        
    def calculate_position_size(self, symbol: str, price: float, 
                                portfolio_value: float, signal: str) -> int:
        """
        Calculate position size based on signal strength and risk management
        
        Args:
            symbol: Asset symbol
            price: Current price
            portfolio_value: Total portfolio value
            signal: Signal (STRONG_BUY, BUY, etc)
        
        Returns:
            Quantity to trade (in shares)
        """
        # Allocation based on signal
        allocation_map = {
            'STRONG_BUY': 0.20,
            'BUY': 0.10,
            'WEAK_BUY': 0.05,
            'HOLD': 0,
            'SELL': 0,
            'STRONG_SELL': 0
        }
        
        allocation = allocation_map.get(signal, 0)
        
        # Check max position limit
        if len(self.portfolio.positions) >= self.max_positions:
            logger.warning(f"Max positions reached ({self.max_positions})")
            return 0
        
        # Check concentration risk
        if symbol in self.portfolio.positions:
            current_position = self.portfolio.positions[symbol]
            current_value = current_position.current_value(price)
            if current_value / portfolio_value > self.max_position_size:
                logger.warning(f"Position size limit reached for {symbol}")
                return 0
        
        # Calculate quantity
        invest_amount = portfolio_value * allocation
        quantity = int(invest_amount / price)
        
        # Adjust to lot size
        quantity = (quantity // self.min_quantity) * self.min_quantity
        
        return quantity
    
    def calculate_fees(self, amount: float, is_buy: bool) -> float:
        """Calculate transaction fees"""
        commission = amount * self.commission_rate
        tax = amount * self.tax_rate if not is_buy else 0
        return commission + tax
    
    def execute_signal(self, symbol: str, analysis: Dict[str, Any], 
                       current_price: float) -> Dict[str, Any]:
        """
        Execute trading signal automatically
        
        Args:
            symbol: Asset symbol
            analysis: Analysis results from bot
            current_price: Current market price
        
        Returns:
            Execution result
        """
        signal = analysis.get('signal', 'HOLD')
        confidence = analysis.get('confidence', 0)
        reason = analysis.get('reason', '')
        
        result = {
            'symbol': symbol,
            'signal': signal,
            'executed': False,
            'action': 'NONE',
            'quantity': 0,
            'price': current_price,
            'message': '',
            'pnl': 0
        }
        
        if not self.auto_trade_enabled:
            result['message'] = 'Auto trading disabled'
            return result
        
        if confidence < self.min_confidence and signal not in ['STRONG_BUY', 'STRONG_SELL']:
            result['message'] = f'Confidence too low: {confidence:.1%} < {self.min_confidence:.1%}'
            return result
        
        portfolio_value = self.portfolio.get_portfolio_value({symbol: current_price})
        
        # Check daily loss limit
        if self.daily_realized_pnl < -portfolio_value * self.max_daily_loss:
            result['message'] = 'Daily loss limit reached'
            return result
        
        # Process BUY signals
        if signal in ['BUY', 'STRONG_BUY', 'WEAK_BUY']:
            quantity = self.calculate_position_size(symbol, current_price, portfolio_value, signal)
            
            if quantity > 0:
                # Calculate fees
                cost = quantity * current_price
                fees = self.calculate_fees(cost, is_buy=True)
                total_cost = cost + fees
                
                if total_cost <= self.portfolio.cash:
                    # Calculate stop loss and take profit
                    stop_loss = current_price * 0.95 if signal == 'STRONG_BUY' else current_price * 0.97
                    take_profit = current_price * 1.10 if signal == 'STRONG_BUY' else current_price * 1.05
                    
                    success = self.portfolio.buy(
                        symbol, current_price, quantity,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        reason=f"{signal} with {confidence:.1%} confidence: {reason}"
                    )
                    
                    if success:
                        result.update({
                            'executed': True,
                            'action': 'BUY',
                            'quantity': quantity,
                            'message': f'Bought {quantity} shares at {current_price:,.2f} (Fees: {fees:,.2f})'
                        })
                        logger.info(f"Paper trade BUY: {quantity} {symbol} @ {current_price:,.2f}")
        
        # Process SELL signals
        elif signal in ['SELL', 'STRONG_SELL']:
            if symbol in self.portfolio.positions:
                position = self.portfolio.positions[symbol]
                revenue = position.quantity * current_price
                fees = self.calculate_fees(revenue, is_buy=False)
                
                pnl = self.portfolio.sell(symbol, current_price, None, reason=f"{signal}: {reason}")
                
                if pnl != 0:
                    self.daily_realized_pnl += pnl
                    
                    result.update({
                        'executed': True,
                        'action': 'SELL',
                        'quantity': position.quantity,
                        'message': f'Sold {position.quantity} shares at {current_price:,.2f}',
                        'pnl': pnl
                    })
                    logger.info(f"Paper trade SELL: {position.quantity} {symbol} | P&L: {pnl:+,.2f}")
        
        return result
    
    def check_stop_loss_take_profit(self, current_prices: Dict[str, float]) -> List[Dict]:
        """
        Check all positions for stop loss or take profit triggers
        
        Args:
            current_prices: Dictionary of current prices
        
        Returns:
            List of executed exits
        """
        executed = []
        
        for symbol, position in list(self.portfolio.positions.items()):
            if symbol not in current_prices:
                continue
            
            current_price = current_prices[symbol]
            
            # Check stop loss
            if position.stop_loss and current_price <= position.stop_loss:
                result = self.portfolio.sell(symbol, current_price, None, reason="STOP LOSS triggered")
                executed.append({
                    'symbol': symbol,
                    'reason': 'STOP_LOSS',
                    'price': current_price,
                    'pnl': result
                })
                logger.warning(f"STOP LOSS triggered for {symbol} at {current_price:,.2f}")
            
            # Check take profit
            elif position.take_profit and current_price >= position.take_profit:
                result = self.portfolio.sell(symbol, current_price, None, reason="TAKE PROFIT triggered")
                executed.append({
                    'symbol': symbol,
                    'reason': 'TAKE_PROFIT',
                    'price': current_price,
                    'pnl': result
                })
                logger.info(f"TAKE PROFIT triggered for {symbol} at {current_price:,.2f}")
        
        return executed
    
    def get_trading_summary(self, current_prices: Dict[str, float]) -> Dict:
        """Get complete trading summary"""
        metrics = self.portfolio.get_performance_metrics(current_prices)
        
        # Add additional metrics
        metrics.update({
            'auto_trade_enabled': self.auto_trade_enabled,
            'max_positions': self.max_positions,
            'current_positions': len(self.portfolio.positions),
            'daily_pnl': self.daily_realized_pnl,
            'pending_orders': len(self.order_manager.get_pending_orders())
        })
        
        return metrics
    
    def reset_daily_pnl(self):
        """Reset daily P&L counter (should be called daily)"""
        today = datetime.now().date()
        if today != self.daily_pnl_start:
            self.daily_pnl_start = today
            self.daily_realized_pnl = 0
            logger.info("Daily P&L reset")
    
    def print_portfolio_summary(self, current_prices: Dict[str, float]):
        """Print fancy portfolio summary"""
        metrics = self.get_trading_summary(current_prices)
        
        print("\n" + "="*70)
        print("📊 PAPER TRADING PORTFOLIO SUMMARY")
        print("="*70)
        print(f"💰 Initial Capital: Rp {metrics['initial_capital']:,.0f}")
        print(f"💵 Current Value: Rp {metrics['current_value']:,.0f}")
        print(f"📈 Total Return: {metrics['total_return']:+.2f}%")
        print(f"💸 Total P&L: Rp {metrics['total_pnl']:+,.0f}")
        print(f"📉 Daily P&L: Rp {metrics['daily_pnl']:+,.0f}")
        print(f"💵 Cash Available: Rp {metrics['cash']:,.0f}")
        print(f"📊 Open Positions: {metrics['current_positions']}/{metrics['max_positions']}")
        print(f"🎯 Win Rate: {metrics['win_rate']:.1f}% ({metrics['winning_trades']}/{metrics['total_trades']})")
        print(f"💰 Avg Win: Rp {metrics['avg_win']:,.0f} | Avg Loss: Rp {metrics['avg_loss']:,.0f}")
        print("="*70)
        
        # Print current positions with P&L
        if self.portfolio.positions:
            print("\n📦 CURRENT POSITIONS:")
            print("-"*70)
            for symbol, pos in self.portfolio.positions.items():
                current_price = current_prices.get(symbol, pos.entry_price)
                pnl = pos.unrealized_pnl(current_price)
                pnl_pct = pos.unrealized_pnl_percent(current_price)
                
                print(f"  {symbol}:")
                print(f"    Quantity: {pos.quantity} shares")
                print(f"    Entry: Rp {pos.entry_price:,.2f} | Current: Rp {current_price:,.2f}")
                print(f"    P&L: Rp {pnl:+,.0f} ({pnl_pct:+.2f}%)")
                if pos.stop_loss:
                    print(f"    Stop Loss: Rp {pos.stop_loss:,.2f}")
                if pos.take_profit:
                    print(f"    Take Profit: Rp {pos.take_profit:,.2f}")
                print()
        print("="*70 + "\n")