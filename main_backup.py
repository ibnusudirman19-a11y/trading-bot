"""
Trading Bot - Smart Screener Edition
Full Indonesian Stocks (IDX80 + LQ45 + Extra)
Auto detect saham layak beli & layak jual
"""
import schedule
import time
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, Any, List, Tuple

# Import config
from config import (
    WATCHLIST, DEFAULT_TIMEFRAME, SCAN_INTERVAL_MINUTES, 
    CSV_FILENAME, SCREENER_FILENAME,
    IDX80_STOCKS, LQ45_ADDITIONAL, EXTRA_STOCKS, FAST_SCAN_STOCKS,
    SCAN_TIER1_ONLY, SCAN_WITH_GOLD, SCAN_CRYPTO,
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
        
        # Weight untuk setiap indikator
        self.weights = {
            'rsi': 25,
            'ema': 20,
            'macd': 20,
            'volume': 15,
            'support_resistance': 20
        }
    
    def analyze_buy_potential(self, data: pd.DataFrame, symbol: str) -> Dict:
        """
        Analisa potensi BELI (layak beli / potensi naik)
        Returns score 0-100
        """
        scores = []
        reasons = []
        
        # 1. RSI Oversold (Bobot 25)
        rsi_result = self.rsi_strategy.analyze(data)
        if rsi_result.get('rsi') and rsi_result['rsi'] <= 30:
            score = 25
            oversold_level = 30 - rsi_result['rsi']
            score += min(oversold_level, 10)  # Bonus makin oversold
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
        
        # Hitung total score
        total_score = sum(scores)
        
        # Tentukan strength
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
        """
        Analisa potensi JUAL (layak jual / take profit)
        Returns score 0-100
        """
        scores = []
        reasons = []
        
        # 1. RSI Overbought (Bobot 25)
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
        
        # 2. EMA Death Cross (Bobot 20)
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
        
        # 3. MACD Bearish (Bobot 20)
        macd_result = self.macd_strategy.analyze(data)
        if macd_result.get('signal') == 'SELL':
            scores.append(20)
            reasons.append("MACD Bearish Crossover")
        elif macd_result.get('histogram') and macd_result['histogram'] < 0:
            scores.append(12)
            reasons.append("MACD Negative Histogram")
        else:
            scores.append(0)
        
        # 4. Volume Analysis (Bobot 15)
        volume_score = self._analyze_volume(data, bullish=False)
        scores.append(volume_score)
        if volume_score >= 10:
            reasons.append("Volume Distribusi")
        elif volume_score >= 5:
            reasons.append("Volume Meningkat Turun")
        
        # 5. Resistance Level (Bobot 20)
        sr_score, sr_reason = self._analyze_support_resistance(data, 'sell')
        scores.append(sr_score)
        if sr_reason:
            reasons.append(sr_reason)
        
        # 6. Profit Taking (Bonus jika ada posisi)
        if position_data and position_data.get('entry_price'):
            profit_pct = ((current_price - position_data['entry_price']) / position_data['entry_price']) * 100
            if profit_pct >= 10:
                scores.append(15)
                reasons.append(f"Take Profit! +{profit_pct:.1f}%")
            elif profit_pct >= 5:
                scores.append(10)
                reasons.append(f"Good Profit: +{profit_pct:.1f}%")
        
        total_score = sum(scores)
        
        # Tentukan strength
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
    
    def scan_all_assets(self, scan_mode: str = "fast", interval: str = DEFAULT_TIMEFRAME) -> Dict:
        """
        Scan semua asset berdasarkan mode
        
        scan_mode:
        - "fast": Hanya 30 saham top
        - "idx80": 80 saham IDX80
        - "full": Semua saham (IDX80 + LQ45 + Extra)
        """
        
        print("\n" + "=" * 80)
        print(f"🔍 SMART SCREENER - SCANNING MODE: {scan_mode.upper()}".center(80))
        print("=" * 80)
        
        results = {}
        
        # Pilih watchlist berdasarkan mode
        if scan_mode == "fast":
            watchlist = FAST_SCAN_STOCKS
            scan_name = "Fast Scan (30 Top Stocks)"
        elif scan_mode == "idx80":
            watchlist = IDX80_STOCKS
            scan_name = f"IDX80 ({len(IDX80_STOCKS)} Most Liquid Stocks)"
        else:
            # Full scan: gabungkan semua
            watchlist = {}
            watchlist.update(IDX80_STOCKS)
            watchlist.update(LQ45_ADDITIONAL)
            watchlist.update(EXTRA_STOCKS)
            scan_name = f"All Stocks ({len(watchlist)} stocks)"
        
        print(f"\n📊 {scan_name}")
        print("-" * 80)
        
        # Scan stocks
        for symbol, name in watchlist.items():
            if not symbol.endswith('.JK'):
                symbol = f"{symbol}.JK"
            
            data = self.market_service.fetch_data(symbol, interval=interval)
            if data is None or data.empty:
                continue
            
            buy_analysis = self.analyze_buy_potential(data, symbol)
            sell_analysis = self.analyze_sell_potential(data, symbol)
            current_price = data['Close'].iloc[-1]
            
            results[symbol] = {
                'symbol': symbol.replace('.JK', ''),
                'name': name,
                'price': current_price,
                'buy': buy_analysis,
                'sell': sell_analysis,
                'timestamp': datetime.now()
            }
            
            # Tampilkan yang punya sinyal (score > 40)
            if buy_analysis['score'] >= 40 or sell_analysis['score'] >= 35:
                self._print_asset_summary(symbol, current_price, buy_analysis, sell_analysis)
        
        # Scan Gold if enabled
        if SCAN_WITH_GOLD:
            print("\n" + "=" * 80)
            print("🔍 SCANNING GOLD".center(80))
            print("=" * 80)
            gold_results = self._scan_gold(interval)
            results.update(gold_results)
        
        # Tampilkan ranking
        self._print_ranking(results)
        
        # Kirim ke Telegram
        if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
            self._send_telegram_summary(results)
        
        # Save to CSV
        self._save_to_csv(results)
        
        return results
    
    def _scan_gold(self, interval: str) -> Dict:
        """Scan gold prices"""
        gold_symbols = {
            "GC=F": "Gold Futures",
            "XAUUSD=X": "Gold Spot USD"
        }
        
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
            
            # Tampilkan summary
            if buy_analysis['score'] >= 35 or sell_analysis['score'] >= 30:
                self._print_asset_summary(symbol, current_price, buy_analysis, sell_analysis)
        
        return results
    
    def _print_asset_summary(self, symbol: str, price: float, buy: Dict, sell: Dict):
        """Print single asset analysis"""
        print(f"\n{'='*70}")
        print(f"📊 {symbol} @ Rp {price:,.0f}" if "JK" in symbol else f"📊 {symbol} @ ${price:,.2f}")
        print(f"{'='*70}")
        
        # Buy Signal
        print(f"\n🟢 POTENTIAL BUY:")
        print(f"   Score: {buy['score']}/100 | {buy['strength']}")
        if buy['reasons']:
            for reason in buy['reasons'][:3]:
                print(f"   ✓ {reason}")
        
        # Sell Signal
        print(f"\n🔴 POTENTIAL SELL:")
        print(f"   Score: {sell['score']}/100 | {sell['strength']}")
        if sell['reasons']:
            for reason in sell['reasons'][:3]:
                print(f"   ✓ {reason}")
        
        # Rekomendasi Final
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
        
        # Buat list untuk ranking (hanya saham Indonesia)
        ranking_list = []
        for symbol, data in results.items():
            if ".JK" in symbol or (not symbol.startswith("GC=") and not symbol.startswith("XAU")):
                ranking_list.append({
                    'symbol': data.get('symbol', symbol).replace('.JK', ''),
                    'name': data.get('name', '')[:15],
                    'price': data['price'],
                    'buy_score': data['buy']['score'],
                    'sell_score': data['sell']['score'],
                    'recommendation': 'BELI' if data['buy']['score'] >= 65 else 
                                     'JUAL' if data['sell']['score'] >= 55 else 
                                     'PANTAU' if data['buy']['score'] >= 50 else 'HOLD'
                })
        
        # Sort by buy score
        ranking_list.sort(key=lambda x: x['buy_score'], reverse=True)
        
        print(f"\n{'Rank':<6} {'Code':<10} {'Name':<17} {'Price':<15} {'Score':<8} {'Rec':<12}")
        print("-" * 75)
        
        for i, item in enumerate(ranking_list[:15], 1):
            emoji = "🟢" if item['recommendation'] == 'BELI' else "🔴" if item['recommendation'] == 'JUAL' else "🟡"
            price_str = f"Rp {item['price']:>10,.0f}"
            print(f"{i:<6} {item['symbol']:<10} {item['name']:<17} {price_str:<15} {item['buy_score']:>3}/100   {emoji} {item['recommendation']:<12}")
    
    def _send_telegram_summary(self, results: Dict):
        """Kirim summary ke Telegram"""
        from services.telegram_service import TelegramService
        telegram = TelegramService()
        
        # Filter saham yang layak beli atau jual
        buy_candidates = []
        sell_candidates = []
        
        for symbol, data in results.items():
            if data['buy']['score'] >= 65:
                buy_candidates.append({
                    'symbol': data.get('symbol', symbol),
                    'price': data['price'],
                    'score': data['buy']['score'],
                    'reasons': data['buy']['reasons'][:2]
                })
            elif data['sell']['score'] >= 55:
                sell_candidates.append({
                    'symbol': data.get('symbol', symbol),
                    'price': data['price'],
                    'score': data['sell']['score'],
                    'reasons': data['sell']['reasons'][:2]
                })
        
        # Build message
        message = "🔔 *SMART SCREENER REPORT*\n\n"
        message += f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        if buy_candidates:
            message += "*🟢 LAYAK BELI (Potensi Naik):*\n"
            for item in buy_candidates[:7]:
                message += f"• *{item['symbol']}* - Rp {item['price']:,.0f}\n"
                message += f"  Score: {item['score']}/100\n"
            message += "\n"
        
        if sell_candidates:
            message += "*🔴 LAYAK JUAL (Take Profit):*\n"
            for item in sell_candidates[:7]:
                message += f"• *{item['symbol']}* - Rp {item['price']:,.0f}\n"
                message += f"  Score: {item['score']}/100\n"
            message += "\n"
        
        if not buy_candidates and not sell_candidates:
            message += "⚠️ Tidak ada sinyal kuat saat ini.\n"
        
        message += "\n💡 *Keterangan:*\n"
        message += "• Score ≥ 65 = Layak Beli\n"
        message += "• Score ≥ 55 = Layak Jual\n"
        message += "• Lakukan riset mandiri sebelum bertransaksi"
        
        telegram.send_message(message)
    
    def _save_to_csv(self, results: Dict):
        """Save screening results to CSV"""
        records = []
        for symbol, data in results.items():
            records.append({
                'timestamp': datetime.now(),
                'symbol': data.get('symbol', symbol),
                'name': data.get('name', ''),
                'price': data['price'],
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


# ============================================
# MAIN APPLICATION
# ============================================

def main():
    """Main entry point"""
    print("""
    ╔══════════════════════════════════════════════════════════════════════════╗
    ║                                                                          ║
    ║     🤖 SMART SCREENER - Full Indonesian Stocks                          ║
    ║     v3.0 - Professional Stock Screener                                  ║
    ║                                                                          ║
    ║     Supported Stocks:                                                    ║
    ║     🔥 IDX80: 80 most liquid stocks                                    ║
    ║     📊 LQ45 Additional: 10 stocks                                      ║
    ║     ⭐ Extra: 20 popular stocks                                        ║
    ║     ⚡ Fast Scan: 30 top stocks                                        ║
    ║                                                                          ║
    ╚══════════════════════════════════════════════════════════════════════════╝
    """)
    
    screener = SmartScreener()
    
    print("\n" + "=" * 50)
    print("PILIH MODE SCAN:")
    print("=" * 50)
    print("1. FAST SCAN (30 saham top) - Recommended")
    print("2. IDX80 SCAN (80 saham likuid)")
    print("3. FULL SCAN (Semua saham)")
    print("4. AUTO SCAN (Setiap 15 menit - Fast Scan)")
    print("5. EXIT")
    print("=" * 50)
    
    mode = input("\nPilihan (1/2/3/4/5): ").strip()
    
    if mode == '1':
        screener.scan_all_assets(scan_mode="fast")
    elif mode == '2':
        screener.scan_all_assets(scan_mode="idx80")
    elif mode == '3':
        screener.scan_all_assets(scan_mode="full")
    elif mode == '4':
        print("\n🔄 Auto scan mode activated. Scanning every 15 minutes...")
        screener.scan_all_assets(scan_mode="fast")
        
        schedule.every(SCAN_INTERVAL_MINUTES).minutes.do(
            lambda: screener.scan_all_assets(scan_mode="fast")
        )
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)
        except KeyboardInterrupt:
            print("\n\n👋 Bot stopped by user")
    else:
        print("👋 Goodbye!")


if __name__ == "__main__":
    main()