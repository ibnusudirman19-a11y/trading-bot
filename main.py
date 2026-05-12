"""
Trading Bot - Smart Screener Edition
Full Indonesian Stocks (IDX80 + LQ45 + Extra)
Auto detect saham layak beli & layak jual
Support Telegram Commands!
"""
import schedule
import time
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple
import threading

# Import config
from config import (
    WATCHLIST, DEFAULT_TIMEFRAME, SCAN_INTERVAL_MINUTES, 
    CSV_FILENAME, SCREENER_FILENAME,
    IDX80_STOCKS, LQ45_ADDITIONAL, EXTRA_STOCKS, FAST_SCAN_STOCKS,
    SCAN_WITH_GOLD,
    INITIAL_CAPITAL, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
)
from utils.logger import get_logger
from services.market_service import MarketService
from services.telegram_service import TelegramService
from services.chart_service import ChartService
from strategy.rsi_strategy import RSIStrategy
from strategy.ema_strategy import EMAStrategy
from strategy.macd_strategy import MACDStrategy

logger = get_logger()


class SmartScreener:
    """
    Smart screener untuk deteksi saham potensial
    Support full Indonesian stocks
    """
    
    def __init__(self):
        self.market_service = MarketService()
        self.telegram_service = TelegramService()
        self.chart_service = ChartService()
        self.rsi_strategy = RSIStrategy()
        self.ema_strategy = EMAStrategy()
        self.macd_strategy = MACDStrategy()
        self.scan_history = []
        self.telegram_bot = None
        
        # Weight untuk setiap indikator
        self.weights = {
            'rsi': 25,
            'ema': 20,
            'macd': 20,
            'volume': 15,
            'support_resistance': 20
        }
    
    def analyze_buy_potential(self, data: pd.DataFrame, symbol: str) -> Dict:
        """Analisa potensi BELI (layak beli / potensi naik) Returns score 0-100"""
        scores = []
        reasons = []
        
        # 1. RSI Oversold (Bobot 25)
        rsi_result = self.rsi_strategy.analyze(data)
        if rsi_result.get('rsi') and rsi_result['rsi'] <= 30:
            score = 25
            oversold_level = 30 - rsi_result['rsi']
            score += min(oversold_level, 10)
            scores.append(score)
            reasons.append(f"RSI Oversold: {rsi_result['rsi']:.1f}")
        elif rsi_result.get('rsi') and rsi_result['rsi'] < 40:
            score = 15
            scores.append(score)
            reasons.append(f"RSI Mendekati Oversold: {rsi_result['rsi']:.1f}")
        else:
            scores.append(0)
        
        # 2. EMA Golden Cross (Bobot 20)
        ema_result = self.ema_strategy.analyze(data)
        if ema_result.get('signal') == 'BUY':
            scores.append(20)
            reasons.append("EMA Golden Cross")
        elif ema_result.get('ema_fast') and ema_result.get('ema_slow'):
            if ema_result['ema_fast'] > ema_result['ema_slow']:
                scores.append(12)
                reasons.append("EMA Uptrend")
            else:
                scores.append(0)
        else:
            scores.append(0)
        
        # 3. MACD Bullish (Bobot 20)
        macd_result = self.macd_strategy.analyze(data)
        if macd_result.get('signal') == 'BUY':
            scores.append(20)
            reasons.append("MACD Bullish Crossover")
        elif macd_result.get('histogram') and macd_result['histogram'] > 0:
            scores.append(12)
            reasons.append("MACD Positive Histogram")
        else:
            scores.append(0)
        
        # 4. Volume Analysis (Bobot 15)
        volume_score = self._analyze_volume(data, bullish=True)
        scores.append(volume_score)
        if volume_score >= 10:
            reasons.append(f"Volume Spike +{volume_score}")
        elif volume_score >= 5:
            reasons.append("Volume Meningkat")
        
        # 5. Support Level (Bobot 20)
        sr_score, sr_reason = self._analyze_support_resistance(data, 'buy')
        scores.append(sr_score)
        if sr_reason:
            reasons.append(sr_reason)
        
        total_score = sum(scores)
        
        if total_score >= 80:
            strength = "🔥 STRONG BUY"
            emoji = "🔥"
        elif total_score >= 65:
            strength = "✅ BUY"
            emoji = "✅"
        elif total_score >= 50:
            strength = "👀 WATCH"
            emoji = "👀"
        elif total_score >= 35:
            strength = "⚡ POTENTIAL"
            emoji = "⚡"
        else:
            strength = "💤 NO SIGNAL"
            emoji = "💤"
        
        return {
            'score': total_score,
            'strength': strength,
            'emoji': emoji,
            'reasons': reasons[:4],
            'action': 'BUY' if total_score >= 50 else 'WATCH' if total_score >= 35 else 'IGNORE',
            'indicators': {
                'rsi': rsi_result.get('rsi'),
                'ema_fast': ema_result.get('ema_fast'),
                'ema_slow': ema_result.get('ema_slow'),
                'macd_signal': macd_result.get('signal')
            }
        }
    
    def analyze_sell_potential(self, data: pd.DataFrame, symbol: str, position_data: Dict = None) -> Dict:
        """Analisa potensi JUAL (layak jual / take profit) Returns score 0-100"""
        scores = []
        reasons = []
        
        rsi_result = self.rsi_strategy.analyze(data)
        current_price = data['Close'].iloc[-1]
        
        if rsi_result.get('rsi') and rsi_result['rsi'] >= 70:
            score = 25
            overbought_level = rsi_result['rsi'] - 70
            score += min(overbought_level, 10)
            scores.append(score)
            reasons.append(f"RSI Overbought: {rsi_result['rsi']:.1f}")
        elif rsi_result.get('rsi') and rsi_result['rsi'] > 60:
            score = 12
            scores.append(score)
            reasons.append(f"RSI Mendekati Overbought: {rsi_result['rsi']:.1f}")
        else:
            scores.append(0)
        
        ema_result = self.ema_strategy.analyze(data)
        if ema_result.get('signal') == 'SELL':
            scores.append(20)
            reasons.append("EMA Death Cross")
        elif ema_result.get('ema_fast') and ema_result.get('ema_slow'):
            if ema_result['ema_fast'] < ema_result['ema_slow']:
                scores.append(12)
                reasons.append("EMA Downtrend")
            else:
                scores.append(0)
        else:
            scores.append(0)
        
        macd_result = self.macd_strategy.analyze(data)
        if macd_result.get('signal') == 'SELL':
            scores.append(20)
            reasons.append("MACD Bearish Crossover")
        elif macd_result.get('histogram') and macd_result['histogram'] < 0:
            scores.append(12)
            reasons.append("MACD Negative Histogram")
        else:
            scores.append(0)
        
        volume_score = self._analyze_volume(data, bullish=False)
        scores.append(volume_score)
        if volume_score >= 10:
            reasons.append("Volume Distribusi")
        elif volume_score >= 5:
            reasons.append("Volume Meningkat Turun")
        
        sr_score, sr_reason = self._analyze_support_resistance(data, 'sell')
        scores.append(sr_score)
        if sr_reason:
            reasons.append(sr_reason)
        
        if position_data and position_data.get('entry_price'):
            profit_pct = ((current_price - position_data['entry_price']) / position_data['entry_price']) * 100
            if profit_pct >= 10:
                scores.append(15)
                reasons.append(f"Take Profit! +{profit_pct:.1f}%")
            elif profit_pct >= 5:
                scores.append(10)
                reasons.append(f"Good Profit: +{profit_pct:.1f}%")
        
        total_score = sum(scores)
        
        if total_score >= 70:
            strength = "🔴 STRONG SELL"
            emoji = "🔴"
        elif total_score >= 55:
            strength = "⚠️ SELL"
            emoji = "⚠️"
        elif total_score >= 40:
            strength = "👀 WATCH"
            emoji = "👀"
        elif total_score >= 25:
            strength = "📉 WEAK"
            emoji = "📉"
        else:
            strength = "💪 HOLD"
            emoji = "💪"
        
        return {
            'score': total_score,
            'strength': strength,
            'emoji': emoji,
            'reasons': reasons[:4],
            'action': 'SELL' if total_score >= 55 else 'HOLD' if total_score >= 40 else 'KEEP',
            'indicators': {
                'rsi': rsi_result.get('rsi'),
                'ema_fast': ema_result.get('ema_fast'),
                'ema_slow': ema_result.get('ema_slow')
            }
        }
    
    def _analyze_volume(self, data: pd.DataFrame, bullish: bool = True) -> int:
        """Analisa volume untuk konfirmasi"""
        if len(data) < 20:
            return 0
        
        current_volume = data['Volume'].iloc[-1]
        avg_volume = data['Volume'].tail(20).mean()
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
        price_change = (data['Close'].iloc[-1] - data['Close'].iloc[-2]) / data['Close'].iloc[-2] if len(data) > 1 else 0
        
        if bullish:
            if volume_ratio > 1.5 and price_change > 0.01:
                return 15
            elif volume_ratio > 1.2 and price_change > 0:
                return 10
            elif price_change > 0:
                return 5
            return 0
        else:
            if volume_ratio > 1.5 and price_change < -0.01:
                return 15
            elif volume_ratio > 1.2 and price_change < 0:
                return 10
            elif price_change < 0:
                return 5
            return 0
    
    def _analyze_support_resistance(self, data: pd.DataFrame, action: str) -> Tuple[int, str]:
        """Analisa support/resistance level sederhana"""
        if len(data) < 50:
            return 0, ""
        
        highs = data['High'].tail(50).values
        lows = data['Low'].tail(50).values
        current_price = data['Close'].iloc[-1]
        
        resistance = max(highs[-10:]) if len(highs) >= 10 else max(highs)
        support = min(lows[-10:]) if len(lows) >= 10 else min(lows)
        
        if action == 'buy':
            distance_to_support = ((current_price - support) / current_price) * 100
            if distance_to_support < 2:
                return 20, f"Mendekati Support: {support:.0f}"
            elif distance_to_support < 5:
                return 12, f"Di atas Support: {support:.0f}"
        else:
            distance_to_resistance = ((resistance - current_price) / current_price) * 100
            if distance_to_resistance < 2:
                return 20, f"Mendekati Resistance: {resistance:.0f}"
            elif distance_to_resistance < 5:
                return 12, f"Di bawah Resistance: {resistance:.0f}"
        
        return 0, ""
    
    def calculate_all_1h_changes(self, interval: str = "5m") -> Dict:
        """Hitung perubahan harga 1 jam untuk semua saham"""
        changes = {}
        watchlist = FAST_SCAN_STOCKS
        
        print("\n📊 Menghitung perubahan harga 1 jam kebelakang...")
        
        for symbol, name in watchlist.items():
            if not symbol.endswith('.JK'):
                symbol_full = f"{symbol}.JK"
            else:
                symbol_full = symbol
            
            data = self.market_service.fetch_data(symbol_full, period="1d", interval=interval)
            
            if data is None or data.empty or len(data) < 2:
                changes[symbol_full] = {
                    'change_percent_1h': 0,
                    'change_abs_1h': 0,
                    'price_1h_ago': None,
                    'trend_1h': 'stable'
                }
                continue
            
            current_price = data['Close'].iloc[-1]
            lookback_map = {'1m': 60, '5m': 12, '15m': 4, '1h': 1}
            lookback = lookback_map.get(interval, 12)
            
            if len(data) > lookback:
                price_1h_ago = data['Close'].iloc[-lookback]
            else:
                price_1h_ago = data['Close'].iloc[0]
            
            change_abs = current_price - price_1h_ago
            change_percent = (change_abs / price_1h_ago) * 100 if price_1h_ago != 0 else 0
            
            if change_percent > 0.5:
                trend = '🚀 naik'
            elif change_percent > 0:
                trend = '📈 naik'
            elif change_percent < -0.5:
                trend = '📉 turun'
            elif change_percent < 0:
                trend = '🔻 turun'
            else:
                trend = '➡️ stabil'
            
            changes[symbol_full] = {
                'change_percent_1h': change_percent,
                'change_abs_1h': change_abs,
                'price_1h_ago': price_1h_ago,
                'trend_1h': trend
            }
        
        print(f"✅ Selesai menghitung perubahan untuk {len(changes)} saham")
        return changes
    
    def scan_all_assets(self, scan_mode: str = "fast", interval: str = DEFAULT_TIMEFRAME) -> Dict:
        """Scan semua asset berdasarkan mode"""
        
        print("\n" + "=" * 80)
        print(f"🔍 SMART SCREENER - SCANNING MODE: {scan_mode.upper()}".center(80))
        print("=" * 80)
        
        results = {}
        
        if scan_mode == "fast":
            watchlist = FAST_SCAN_STOCKS
            scan_name = "Fast Scan (30 Top Stocks)"
        elif scan_mode == "idx80":
            watchlist = IDX80_STOCKS
            scan_name = f"IDX80 ({len(IDX80_STOCKS)} Most Liquid Stocks)"
        else:
            watchlist = {}
            watchlist.update(IDX80_STOCKS)
            watchlist.update(LQ45_ADDITIONAL)
            watchlist.update(EXTRA_STOCKS)
            scan_name = f"All Stocks ({len(watchlist)} stocks)"
        
        print(f"\n📊 {scan_name}")
        print("-" * 80)
        
        # Hitung perubahan 1 jam
        price_changes = self.calculate_all_1h_changes(interval="5m")
        
        for symbol, name in watchlist.items():
            if not symbol.endswith('.JK'):
                symbol = f"{symbol}.JK"
            
            data = self.market_service.fetch_data(symbol, interval=interval)
            if data is None or data.empty:
                continue
            
            buy_analysis = self.analyze_buy_potential(data, symbol)
            sell_analysis = self.analyze_sell_potential(data, symbol)
            current_price = data['Close'].iloc[-1]
            
            # Add 1-hour change to results
            change_data = price_changes.get(symbol, {})
            
            results[symbol] = {
                'symbol': symbol.replace('.JK', ''),
                'name': name,
                'price': current_price,
                'buy': buy_analysis,
                'sell': sell_analysis,
                'change_1h_percent': change_data.get('change_percent_1h', 0),
                'change_1h_abs': change_data.get('change_abs_1h', 0),
                'trend_1h': change_data.get('trend_1h', 'stabil'),
                'timestamp': datetime.now()
            }
            
            if buy_analysis['score'] >= 40 or sell_analysis['score'] >= 35:
                self._print_asset_summary(symbol, current_price, buy_analysis, sell_analysis, change_data)
        
        if SCAN_WITH_GOLD:
            print("\n" + "=" * 80)
            print("🔍 SCANNING GOLD".center(80))
            print("=" * 80)
            gold_results = self._scan_gold(interval)
            results.update(gold_results)
        
        self._print_ranking(results)
        
        # Kirim ke Telegram dengan data 1 jam
        if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
            self._send_telegram_summary(results, price_changes)
        
        self._save_to_csv(results)
        
        return results
    
    def _scan_gold(self, interval: str) -> Dict:
        """Scan gold prices"""
        gold_symbols = {"GC=F": "Gold Futures", "XAUUSD=X": "Gold Spot USD"}
        results = {}
        
        for symbol, name in gold_symbols.items():
            data = self.market_service.fetch_data(symbol, interval=interval)
            if data is None or data.empty:
                continue
            
            buy_analysis = self.analyze_buy_potential(data, symbol)
            sell_analysis = self.analyze_sell_potential(data, symbol)
            current_price = data['Close'].iloc[-1]
            
            results[symbol] = {
                'symbol': symbol,
                'name': name,
                'price': current_price,
                'buy': buy_analysis,
                'sell': sell_analysis,
                'timestamp': datetime.now()
            }
            
            if buy_analysis['score'] >= 35 or sell_analysis['score'] >= 30:
                self._print_asset_summary(symbol, current_price, buy_analysis, sell_analysis)
        
        return results
    
    def _print_asset_summary(self, symbol: str, price: float, buy: Dict, sell: Dict, change_data: Dict = None):
        """Print single asset analysis with 1-hour change"""
        print(f"\n{'='*70}")
        print(f"📊 {symbol} @ Rp {price:,.0f}" if "JK" in symbol else f"📊 {symbol} @ ${price:,.2f}")
        print(f"{'='*70}")
        
        # Tampilkan perubahan 1 jam
        if change_data:
            change_pct = change_data.get('change_percent_1h', 0)
            change_abs = change_data.get('change_abs_1h', 0)
            trend = change_data.get('trend_1h', 'stabil')
            if change_pct > 0:
                print(f"\n📈 1 JAM: +{change_abs:,.0f} (+{change_pct:.2f}%) {trend}")
            elif change_pct < 0:
                print(f"\n📉 1 JAM: {change_abs:,.0f} ({change_pct:.2f}%) {trend}")
            else:
                print(f"\n➡️ 1 JAM: 0 (0.00%) {trend}")
        
        print(f"\n🟢 POTENTIAL BUY:")
        print(f"   Score: {buy['score']}/100 | {buy['strength']}")
        if buy['reasons']:
            for reason in buy['reasons'][:3]:
                print(f"   ✓ {reason}")
        
        print(f"\n🔴 POTENTIAL SELL:")
        print(f"   Score: {sell['score']}/100 | {sell['strength']}")
        if sell['reasons']:
            for reason in sell['reasons'][:3]:
                print(f"   ✓ {reason}")
        
        if buy['score'] >= 65:
            print(f"\n🎯 REKOMENDASI: {buy['emoji']} LAYAK BELI (Buy Signal)")
        elif sell['score'] >= 55:
            print(f"\n🎯 REKOMENDASI: {sell['emoji']} LAYAK JUAL (Sell Signal)")
        elif buy['score'] >= 50:
            print(f"\n🎯 REKOMENDASI: 👀 PANTAU (Watchlist)")
        else:
            print(f"\n🎯 REKOMENDASI: 💤 HOLD / TUNGGU")
    
    def _print_ranking(self, results: Dict):
        """Print ranking saham berdasarkan potensi"""
        print("\n" + "=" * 80)
        print("🏆 RANKING SAHAM - POTENSI BELI TERTINGGI".center(80))
        print("=" * 80)
        
        ranking_list = []
        for symbol, data in results.items():
            if ".JK" in symbol or (not symbol.startswith("GC=") and not symbol.startswith("XAU")):
                ranking_list.append({
                    'symbol': data.get('symbol', symbol).replace('.JK', ''),
                    'name': data.get('name', '')[:15],
                    'price': data['price'],
                    'buy_score': data['buy']['score'],
                    'change_1h': data.get('change_1h_percent', 0),
                    'recommendation': 'BELI' if data['buy']['score'] >= 65 else 
                                     'JUAL' if data['sell']['score'] >= 55 else 
                                     'PANTAU' if data['buy']['score'] >= 50 else 'HOLD'
                })
        
        ranking_list.sort(key=lambda x: x['buy_score'], reverse=True)
        
        print(f"\n{'Rank':<6} {'Code':<10} {'Name':<17} {'Price':<15} {'1h':<10} {'Score':<8} {'Rec':<12}")
        print("-" * 85)
        
        for i, item in enumerate(ranking_list[:15], 1):
            emoji = "🟢" if item['recommendation'] == 'BELI' else "🔴" if item['recommendation'] == 'JUAL' else "🟡"
            price_str = f"Rp {item['price']:>10,.0f}"
            change_str = f"{item['change_1h']:+.1f}%"
            print(f"{i:<6} {item['symbol']:<10} {item['name']:<17} {price_str:<15} {change_str:<10} {item['buy_score']:>3}/100   {emoji} {item['recommendation']:<12}")
    
    def _send_telegram_summary(self, results: Dict, price_changes: Dict = None):
        """Kirim summary ke Telegram dengan data perubahan 1 jam"""
        try:
            telegram = TelegramService()
            
            if not telegram.enabled:
                print("⚠️ Telegram not configured")
                return
            
            # Filter candidates
            buy_candidates = []
            sell_candidates = []
            
            for symbol, data in results.items():
                buy_score = data['buy']['score']
                sell_score = data['sell']['score']
                
                change_data = price_changes.get(symbol, {}) if price_changes else {}
                change_percent = change_data.get('change_percent_1h', 0)
                change_abs = change_data.get('change_abs_1h', 0)
                
                if buy_score >= 50:
                    buy_candidates.append({
                        'symbol': data.get('symbol', symbol),
                        'name': data.get('name', ''),
                        'price': data['price'],
                        'score': buy_score,
                        'change_percent': change_percent,
                        'change_abs': change_abs,
                        'strength': data['buy']['strength']
                    })
                elif sell_score >= 45:
                    sell_candidates.append({
                        'symbol': data.get('symbol', symbol),
                        'name': data.get('name', ''),
                        'price': data['price'],
                        'score': sell_score,
                        'change_percent': change_percent,
                        'change_abs': change_abs,
                        'strength': data['sell']['strength']
                    })
            
            # Build message
            message = "🔔 <b>📊 SMART SCREENER REPORT</b>\n"
            message += f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            message += f"{'─' * 35}\n\n"
            
            # Market condition
            if buy_candidates:
                message += f"🟢 <b>MARKET: BULLISH</b> ({len(buy_candidates)} signals)\n\n"
            elif sell_candidates:
                message += f"🔴 <b>MARKET: BEARISH</b> ({len(sell_candidates)} signals)\n\n"
            else:
                message += f"🟡 <b>MARKET: NEUTRAL</b>\n\n"
            
            # BUY Candidates
            if buy_candidates:
                message += "<b>🟢 LAYAK BELI (Potensi Naik)</b>\n"
                message += "────────────────\n"
                for item in buy_candidates[:7]:
                    if item['change_percent'] > 0:
                        change_text = f"📈 +{item['change_abs']:,.0f} (+{item['change_percent']:.2f}%)"
                    elif item['change_percent'] < 0:
                        change_text = f"📉 {item['change_abs']:,.0f} ({item['change_percent']:.2f}%)"
                    else:
                        change_text = "➡️ 0 (0%)"
                    
                    message += f"\n<b>{item['symbol']}</b>"
                    if item.get('name'):
                        message += f"\n└ <i>{item['name'][:25]}</i>"
                    message += f"\n├ 💰 Harga: Rp {item['price']:,.0f}"
                    message += f"\n├ 📊 1 jam: {change_text}"
                    message += f"\n└ 🎯 Score: {item['score']}/100 | {item['strength']}"
                message += "\n"
            
            # SELL Candidates
            if sell_candidates:
                message += "\n<b>🔴 LAYAK JUAL (Take Profit)</b>\n"
                message += "────────────────\n"
                for item in sell_candidates[:5]:
                    if item['change_percent'] > 0:
                        change_text = f"📈 +{item['change_abs']:,.0f} (+{item['change_percent']:.2f}%)"
                    elif item['change_percent'] < 0:
                        change_text = f"📉 {item['change_abs']:,.0f} ({item['change_percent']:.2f}%)"
                    else:
                        change_text = "➡️ 0 (0%)"
                    
                    message += f"\n<b>{item['symbol']}</b>"
                    message += f"\n├ 💰 Harga: Rp {item['price']:,.0f}"
                    message += f"\n├ 📊 1 jam: {change_text}"
                    message += f"\n└ 🎯 Score: {item['score']}/100 | {item['strength']}"
                message += "\n"
            
            # No signal
            if not buy_candidates and not sell_candidates:
                # Tampilkan top 5 saham dengan score tertinggi
                top_stocks = []
                for symbol, data in results.items():
                    if ".JK" in symbol:
                        top_stocks.append({
                            'symbol': data.get('symbol', symbol),
                            'price': data['price'],
                            'score': data['buy']['score']
                        })
                top_stocks.sort(key=lambda x: x['score'], reverse=True)
                
                message += "⚠️ <b>Tidak ada sinyal kuat saat ini.</b>\n\n"
                message += "<b>📊 Top 5 Saham (Score Tertinggi):</b>\n"
                for item in top_stocks[:5]:
                    message += f"• {item['symbol']} - Rp {item['price']:,.0f} (Score: {item['score']}/100)\n"
            
            # Footer
            one_hour_ago = (datetime.now() - timedelta(hours=1)).strftime('%H:%M')
            message += f"\n{'─' * 35}\n"
            message += f"💡 <i>Keterangan:</i>\n"
            message += f"• Score ≥ 65 = LAYAK BELI\n"
            message += f"• Score ≥ 55 = LAYAK JUAL\n"
            message += f"• Perubahan 1 jam = dari jam {one_hour_ago}\n"
            message += f"• Lakukan riset mandiri sebelum bertransaksi"
            
            telegram.send_message(message)
            
        except Exception as e:
            print(f"❌ Error sending Telegram summary: {str(e)}")
    
    def _save_to_csv(self, results: Dict):
        """Save screening results to CSV"""
        records = []
        for symbol, data in results.items():
            records.append({
                'timestamp': datetime.now(),
                'symbol': data.get('symbol', symbol),
                'name': data.get('name', ''),
                'price': data['price'],
                'change_1h_percent': data.get('change_1h_percent', 0),
                'change_1h_abs': data.get('change_1h_abs', 0),
                'buy_score': data['buy']['score'],
                'buy_action': data['buy']['action'],
                'sell_score': data['sell']['score'],
                'sell_action': data['sell']['action'],
                'recommendation': 'BUY' if data['buy']['score'] >= 65 else 'SELL' if data['sell']['score'] >= 55 else 'WATCH'
            })
        
        df = pd.DataFrame(records)
        
        if SCREENER_FILENAME.exists():
            existing = pd.read_csv(SCREENER_FILENAME)
            df = pd.concat([existing, df], ignore_index=True)
        
        df.to_csv(SCREENER_FILENAME, index=False)
        print(f"\n💾 Screener results saved to {SCREENER_FILENAME}")
    
    def start_telegram_bot_mode(self):
        """Start interactive Telegram bot mode"""
        try:
            from services.telegram_bot import TelegramBotHandler
            
            print("\n🤖 Starting Telegram Bot Mode...")
            print("=" * 50)
            print("Bot akan menerima perintah dari Telegram:")
            print("  /start - Menu utama")
            print("  /help - Bantuan")
            print("  /scan - Scan market sekarang")
            print("  /top - Top 10 saham")
            print("  /price BBCA - Cek harga")
            print("  /signal BBCA - Analisis sinyal")
            print("=" * 50)
            print("\n⚠️ Bot akan terus berjalan. Tekan Ctrl+C untuk berhenti.\n")
            
            bot_handler = TelegramBotHandler(
                screener_instance=self,
                market_service=self.market_service,
                portfolio=None
            )
            
            # Jalankan di thread terpisah
            bot_thread = threading.Thread(target=bot_handler.start, daemon=True)
            bot_thread.start()
            
            # Keep main thread alive
            while True:
                time.sleep(1)
                
        except ImportError:
            print("❌ Telegram Bot module not found. Install with: pip install python-telegram-bot")
        except Exception as e:
            print(f"❌ Error starting Telegram bot: {str(e)}")


# ============================================
# MAIN APPLICATION
# ============================================

def main():
    """Main entry point"""
    print("""
    ╔══════════════════════════════════════════════════════════════════════════╗
    ║                                                                          ║
    ║     🤖 SMART SCREENER - Full Indonesian Stocks                          ║
    ║     v4.0 - Professional Stock Screener with 1-Hour Change               ║
    ║                                                                          ║
    ║     Supported Stocks:                                                    ║
    ║     🔥 IDX80: 80 most liquid stocks                                    ║
    ║     📊 LQ45 Additional: 10 stocks                                      ║
    ║     ⭐ Extra: 20 popular stocks                                        ║
    ║     ⚡ Fast Scan: 30 top stocks                                        ║
    ║                                                                          ║
    ║     📊 New: Tampilkan perubahan harga 1 jam kebelakang!                 ║
    ║     🤖 New: Telegram interactive commands!                              ║
    ║                                                                          ║
    ╚══════════════════════════════════════════════════════════════════════════╝
    """)
    
    screener = SmartScreener()
    
    print("\n" + "=" * 50)
    print("PILIH MODE:")
    print("=" * 50)
    print("1. FAST SCAN (30 saham top) - Recommended")
    print("2. IDX80 SCAN (80 saham likuid)")
    print("3. FULL SCAN (Semua saham)")
    print("4. AUTO SCAN (Setiap 15 menit - Fast Scan)")
    print("5. TELEGRAM BOT MODE (Terima perintah dari Telegram) ⭐ NEW")
    print("6. EXIT")
    print("=" * 50)
    
    mode = input("\nPilihan (1/2/3/4/5/6): ").strip()
    
    if mode == '1':
        screener.scan_all_assets(scan_mode="fast")
        print("\n✅ Scan selesai! Cek file data/screener_results.csv untuk detail.")
        
    elif mode == '2':
        screener.scan_all_assets(scan_mode="idx80")
        print("\n✅ Scan selesai! Cek file data/screener_results.csv untuk detail.")
        
    elif mode == '3':
        screener.scan_all_assets(scan_mode="full")
        print("\n✅ Scan selesai! Cek file data/screener_results.csv untuk detail.")
        
    elif mode == '4':
        print("\n🔄 Auto scan mode activated. Scanning every 15 minutes...")
        print("📊 Hasil scan akan otomatis dikirim ke Telegram (jika dikonfigurasi)")
        print("⚠️ Tekan Ctrl+C untuk berhenti\n")
        
        # Scan pertama
        screener.scan_all_assets(scan_mode="fast")
        
        # Jadwalkan scan berikutnya
        schedule.every(SCAN_INTERVAL_MINUTES).minutes.do(
            lambda: screener.scan_all_assets(scan_mode="fast")
        )
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)
        except KeyboardInterrupt:
            print("\n\n👋 Auto scan stopped by user")
            
    elif mode == '5':
        # Cek apakah telegram token tersedia
        if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "":
            print("\n❌ Telegram token tidak ditemukan!")
            print("Silakan set TELEGRAM_BOT_TOKEN di environment variable atau .env file")
            print("\nCara setup:")
            print("1. Buka Telegram, cari @BotFather")
            print("2. Buat bot baru dengan /newbot")
            print("3. Copy token yang diberikan")
            print("4. Set environment variable: $env:TELEGRAM_BOT_TOKEN='token_anda'")
            return
        
        if not TELEGRAM_CHAT_ID or TELEGRAM_CHAT_ID == "":
            print("\n⚠️ Telegram CHAT_ID tidak ditemukan!")
            print("Bot akan tetap berjalan, tapi Anda perlu mengirim pesan dulu ke bot")
            print("agar bisa mendapatkan response.")
        
        screener.start_telegram_bot_mode()
        
    else:
        print("👋 Goodbye!")
# ============================================
# CLOUD MODE - Untuk Railway
# ============================================

def cloud_mode():
    """Mode untuk running di cloud"""
    import schedule
    import time
    import os
    
    print("=" * 60)
    print("🚀 TRADING BOT - CLOUD MODE ACTIVE")
    print("=" * 60)
    print(f"📊 Scan setiap {SCAN_INTERVAL_MINUTES} menit")
    print(f"🤖 Telegram: {'ENABLED' if TELEGRAM_BOT_TOKEN else 'DISABLED'}")
    print("=" * 60)
    
    screener = SmartScreener()
    
    # Scan pertama kali
    screener.scan_all_assets(scan_mode="fast")
    
    # Jadwalkan scan berikutnya
    schedule.every(SCAN_INTERVAL_MINUTES).minutes.do(
        lambda: screener.scan_all_assets(scan_mode="fast")
    )
    
    # Loop forever
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    import os
    
    # Deteksi apakah running di Railway
    if os.environ.get('RAILWAY_ENVIRONMENT'):
        # Mode Cloud - Auto scan
        cloud_mode()
    else:
        # Mode Local - Menu interaktif
        main()