"""
Telegram notification service - Full version with stock names and 1-hour changes
"""
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from utils.logger import get_logger
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, FAST_SCAN_STOCKS, IDX80_STOCKS

logger = get_logger()


class TelegramService:
    """Service untuk mengirim notifikasi ke Telegram"""
    
    def __init__(self):
        self.bot_token = TELEGRAM_BOT_TOKEN
        self.chat_id = TELEGRAM_CHAT_ID
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"
        
        # Load stock names
        self.stock_names = {}
        self.stock_names.update(FAST_SCAN_STOCKS)
        self.stock_names.update(IDX80_STOCKS)
        
        if not self.bot_token or self.bot_token == "" or not self.chat_id or self.chat_id == "":
            logger.warning("Telegram not configured. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID")
            self.enabled = False
        else:
            self.enabled = True
            self._test_connection()
    
    def _test_connection(self):
        """Test koneksi ke Telegram API"""
        try:
            response = requests.get(f"{self.base_url}/getMe", timeout=10)
            if response.status_code == 200:
                logger.info("Telegram service connected successfully")
            else:
                logger.error(f"Telegram connection failed: {response.status_code}")
                self.enabled = False
        except Exception as e:
            logger.error(f"Telegram connection error: {str(e)}")
            self.enabled = False
    
    def send_message(self, message: str) -> bool:
        """Send message to Telegram"""
        if not self.enabled:
            logger.debug("Telegram disabled, message not sent")
            return False
        
        try:
            url = f"{self.base_url}/sendMessage"
            payload = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": "HTML"
            }
            
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                logger.info("Telegram message sent successfully")
                return True
            else:
                logger.error(f"Failed to send message: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending Telegram message: {str(e)}")
            return False
    
    def get_stock_name(self, symbol: str) -> str:
        """Get full stock name from symbol"""
        # Clean symbol
        clean_symbol = symbol.replace('.JK', '')
        return self.stock_names.get(clean_symbol, self.stock_names.get(symbol, ''))
    
    def send_screener_report(self, results: Dict, price_changes: Dict = None) -> bool:
        """
        Send screener report with stock names and 1-hour price changes
        """
        if not self.enabled:
            return False
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Header
        message = f"🔔 <b>SMART SCREENER REPORT</b>\n"
        message += f"📅 {timestamp}\n"
        message += f"{'─' * 35}\n\n"
        
        # Collect candidates
        buy_candidates = []
        sell_candidates = []
        watch_candidates = []
        
        for symbol, data in results.items():
            buy_score = data.get('buy', {}).get('score', 0)
            sell_score = data.get('sell', {}).get('score', 0)
            
            # Get stock name
            stock_name = self.get_stock_name(symbol)
            
            # Get 1-hour change data
            change_data = price_changes.get(symbol, {}) if price_changes else {}
            change_percent = change_data.get('change_percent_1h', 0)
            change_abs = change_data.get('change_abs_1h', 0)
            
            if buy_score >= 65:
                buy_candidates.append({
                    'symbol': symbol.replace('.JK', ''),
                    'name': stock_name,
                    'price': data['price'],
                    'score': buy_score,
                    'strength': data.get('buy', {}).get('strength', ''),
                    'change_percent': change_percent,
                    'change_abs': change_abs,
                    'reasons': data.get('buy', {}).get('reasons', [])
                })
            elif sell_score >= 55:
                sell_candidates.append({
                    'symbol': symbol.replace('.JK', ''),
                    'name': stock_name,
                    'price': data['price'],
                    'score': sell_score,
                    'strength': data.get('sell', {}).get('strength', ''),
                    'change_percent': change_percent,
                    'change_abs': change_abs,
                    'reasons': data.get('sell', {}).get('reasons', [])
                })
            elif buy_score >= 50:
                watch_candidates.append({
                    'symbol': symbol.replace('.JK', ''),
                    'name': stock_name,
                    'price': data['price'],
                    'score': buy_score,
                    'change_percent': change_percent,
                    'change_abs': change_abs
                })
        
        # ========================================
        # BUY CANDIDATES SECTION
        # ========================================
        if buy_candidates:
            message += "🟢 <b>LAYAK BELI (Potensi Naik)</b>\n"
            message += "───────────────────────────────────\n"
            
            for item in buy_candidates[:10]:
                # Format 1-hour change
                if item['change_percent'] > 0:
                    change_emoji = "📈"
                    change_text = f"{change_emoji} +{item['change_abs']:,.0f} (+{item['change_percent']:.2f}%)"
                elif item['change_percent'] < 0:
                    change_emoji = "📉"
                    change_text = f"{change_emoji} {item['change_abs']:,.0f} ({item['change_percent']:.2f}%)"
                else:
                    change_emoji = "➡️"
                    change_text = f"{change_emoji} 0 (0.00%)"
                
                message += f"\n<b>{item['symbol']}</b>"
                if item['name']:
                    message += f"\n└ <i>{item['name'][:30]}</i>"
                message += f"\n├ 💰 Harga: Rp {item['price']:,.0f}"
                message += f"\n├ 📊 1 jam: {change_text}"
                message += f"\n├ 🎯 Score: {item['score']}/100 | {item['strength']}"
                if item.get('reasons'):
                    first_reason = item['reasons'][0][:45]
                    message += f"\n└ 💡 {first_reason}"
            message += "\n"
        
        # ========================================
        # SELL CANDIDATES SECTION
        # ========================================
        if sell_candidates:
            message += "\n🔴 <b>LAYAK JUAL (Take Profit)</b>\n"
            message += "───────────────────────────────────\n"
            
            for item in sell_candidates[:7]:
                # Format 1-hour change
                if item['change_percent'] > 0:
                    change_emoji = "📈"
                    change_text = f"{change_emoji} +{item['change_abs']:,.0f} (+{item['change_percent']:.2f}%)"
                elif item['change_percent'] < 0:
                    change_emoji = "📉"
                    change_text = f"{change_emoji} {item['change_abs']:,.0f} ({item['change_percent']:.2f}%)"
                else:
                    change_emoji = "➡️"
                    change_text = f"{change_emoji} 0 (0.00%)"
                
                message += f"\n<b>{item['symbol']}</b>"
                if item['name']:
                    message += f"\n└ <i>{item['name'][:30]}</i>"
                message += f"\n├ 💰 Harga: Rp {item['price']:,.0f}"
                message += f"\n├ 📊 1 jam: {change_text}"
                message += f"\n├ 🎯 Score: {item['score']}/100 | {item['strength']}"
                if item.get('reasons'):
                    first_reason = item['reasons'][0][:45]
                    message += f"\n└ 💡 {first_reason}"
            message += "\n"
        
        # ========================================
        # WATCH CANDIDATES SECTION
        # ========================================
        if watch_candidates and not buy_candidates:
            message += "\n🟡 <b>PERHATIKAN (Watchlist)</b>\n"
            message += "───────────────────────────────────\n"
            
            for item in watch_candidates[:7]:
                # Format 1-hour change
                if item['change_percent'] > 0:
                    change_text = f"+{item['change_abs']:,.0f} (+{item['change_percent']:.2f}%)"
                elif item['change_percent'] < 0:
                    change_text = f"{item['change_abs']:,.0f} ({item['change_percent']:.2f}%)"
                else:
                    change_text = "Stable"
                
                message += f"\n• <b>{item['symbol']}</b>"
                if item['name']:
                    message += f" - {item['name'][:25]}"
                message += f"\n  💰 Rp {item['price']:,.0f} | 📊 {change_text} | Score: {item['score']}/100"
            message += "\n"
        
        # ========================================
        # NO SIGNAL MESSAGE
        # ========================================
        if not buy_candidates and not sell_candidates and not watch_candidates:
            message += "⚠️ <b>Tidak ada sinyal kuat saat ini.</b>\n\n"
            message += "Kemungkinan penyebab:\n"
            message += "• Market sedang konsolidasi (sideways)\n"
            message += "• Belum ada pergerakan signifikan dalam 1 jam\n"
            message += "• Coba scan lagi dalam beberapa jam\n"
        
        # ========================================
        # FOOTER WITH SUMMARY
        # ========================================
        one_hour_ago = (datetime.now() - timedelta(hours=1)).strftime('%H:%M')
        message += f"\n{'─' * 35}\n"
        message += f"📊 <b>Ringkasan:</b>\n"
        message += f"• BUY Signal: {len(buy_candidates)} saham\n"
        message += f"• SELL Signal: {len(sell_candidates)} saham\n"
        message += f"• Watchlist: {len(watch_candidates)} saham\n"
        message += f"\n💡 <i>Keterangan:</i>\n"
        message += f"• Score ≥ 65 = Layak Beli\n"
        message += f"• Score ≥ 55 = Layak Jual\n"
        message += f"• Perubahan harga 1 jam terakhir (dari jam {one_hour_ago})\n"
        message += f"• Lakukan riset mandiri sebelum bertransaksi"
        
        return self.send_message(message)
    
    def send_alert_with_details(self, symbol: str, signal: str, price: float,
                                 change_percent_1h: float, change_abs_1h: float,
                                 score: int, reason: str) -> bool:
        """
        Kirim alert individual dengan detail lengkap
        """
        if not self.enabled:
            return False
        
        stock_name = self.get_stock_name(symbol)
        emoji = "🟢" if "BUY" in signal else "🔴" if "SELL" in signal else "🟡"
        
        # Format 1-hour change
        if change_percent_1h > 0:
            change_emoji = "📈"
            change_text = f"{change_emoji} +{change_abs_1h:,.0f} (+{change_percent_1h:.2f}%) dalam 1 jam"
        elif change_percent_1h < 0:
            change_emoji = "📉"
            change_text = f"{change_emoji} {change_abs_1h:,.0f} ({change_percent_1h:.2f}%) dalam 1 jam"
        else:
            change_emoji = "➡️"
            change_text = f"{change_emoji} 0 (0.00%) dalam 1 jam"
        
        message = f"{emoji} <b>⚠️ SIGNAL: {symbol}</b>\n"
        if stock_name:
            message += f"└ <i>{stock_name[:35]}</i>\n"
        message += f"\n💰 <b>Harga</b>: Rp {price:,.0f}\n"
        message += f"📊 <b>Pergerakan 1 jam</b>: {change_text}\n"
        message += f"🎯 <b>Score</b>: {score}/100 | {signal}\n"
        message += f"💡 <b>Alasan</b>: {reason[:60]}\n"
        message += f"⏰ {datetime.now().strftime('%H:%M:%S')}"
        
        return self.send_message(message)