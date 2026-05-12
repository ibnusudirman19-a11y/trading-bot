"""
Telegram Bot Handler - Menerima dan merespon perintah dari user
"""
import threading
import time
from datetime import datetime
from typing import Dict, Any

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

from utils.logger import get_logger
from config import TELEGRAM_BOT_TOKEN

logger = get_logger()


class TelegramBotHandler:
    """
    Handler untuk menerima perintah dari Telegram
    """
    
    def __init__(self, screener_instance=None, market_service=None, portfolio=None):
        self.application = None
        self.screener = screener_instance
        self.market_service = market_service
        self.portfolio = portfolio
        self.is_running = False
        
        if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "":
            logger.error("Telegram bot token not configured!")
            return
        
        # Buat application
        self.application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        
        # Register handlers
        self._register_handlers()
        
        logger.info("Telegram Bot Handler initialized")
    
    def _register_handlers(self):
        """Register semua command handlers"""
        # Command handlers
        self.application.add_handler(CommandHandler("start", self.cmd_start))
        self.application.add_handler(CommandHandler("help", self.cmd_help))
        self.application.add_handler(CommandHandler("scan", self.cmd_scan))
        self.application.add_handler(CommandHandler("top", self.cmd_top))
        self.application.add_handler(CommandHandler("price", self.cmd_price))
        self.application.add_handler(CommandHandler("signal", self.cmd_signal))
        self.application.add_handler(CommandHandler("portfolio", self.cmd_portfolio))
        
        # Message handler untuk pesan teks biasa
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Error handler
        self.application.add_error_handler(self.error_handler)
    
    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk /start"""
        welcome_message = """
🤖 <b>Selamat datang di Trading Bot!</b>

Bot ini membantu menganalisis saham Indonesia dan memberikan rekomendasi trading.

<b>📋 Perintah yang tersedia:</b>
/start - Menampilkan pesan ini
/help - Bantuan lengkap
/scan - Scan market sekarang
/top - Top 10 saham terbaik
/price [kode] - Cek harga saham (contoh: /price BBCA)
/signal [kode] - Analisis sinyal saham (contoh: /signal BBCA)
/portfolio - Lihat portfolio paper trading

<b>💡 Contoh penggunaan:</b>
/price BBCA    → Cek harga BBCA
/signal ASII   → Analisis ASII
/scan          → Scan semua saham

<b>⚠️ Disclaimer:</b>
Data untuk edukasi, bukan rekomendasi investasi.
Lakukan riset mandiri sebelum bertransaksi.
        """
        await update.message.reply_text(welcome_message, parse_mode='HTML')
    
    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk /help"""
        help_message = """
<b>📚 Panduan Lengkap Perintah</b>

<b>1. Scan Market</b>
/scan - Scan semua saham sekaligus
Hasil: Menampilkan saham dengan sinyal BUY/SELL

<b>2. Cek Harga</b>
/price BBCA - Cek harga BBCA
/price ASII - Cek harga ASII
/price TLKM - Cek harga TLKM

<b>3. Analisis Sinyal</b>
/signal BBCA - Analisis lengkap BBCA
Menampilkan: RSI, EMA, MACD, dan rekomendasi

<b>4. Top Saham</b>
/top - Menampilkan 10 saham dengan skor tertinggi

<b>5. Portfolio</b>
/portfolio - Lihat portfolio paper trading (aktifkan paper trading dulu)

<b>6. Format Kode Saham</b>
Gunakan kode tanpa .JK (contoh: BBCA, ASII, TLKM, BBRI)

<b>📊 Indikator yang digunakan:</b>
• RSI (Relative Strength Index)
• EMA 9 & EMA 21 (Exponential Moving Average)
• MACD (Moving Average Convergence Divergence)
• Volume Analysis
• Support & Resistance
        """
        await update.message.reply_text(help_message, parse_mode='HTML')
    
    async def cmd_scan(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk /scan - Scan market sekarang"""
        await update.message.reply_text("🔍 Memulai scan market... Mohon tunggu sebentar...")
        
        if self.screener:
            try:
                # Jalankan scan di thread terpisah agar tidak blocking
                results = self.screener.scan_all_assets(scan_mode="fast")
                
                # Kirim ringkasan
                summary = self._format_scan_summary(results)
                await update.message.reply_text(summary, parse_mode='HTML')
            except Exception as e:
                await update.message.reply_text(f"❌ Error saat scan: {str(e)}")
        else:
            await update.message.reply_text("❌ Scanner tidak tersedia")
    
    async def cmd_top(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk /top - Top 10 saham"""
        await update.message.reply_text("🏆 Mengambil top 10 saham...")
        
        if self.screener:
            try:
                # Scan dulu
                results = self.screener.scan_all_assets(scan_mode="fast")
                top_message = self._format_top_stocks(results)
                await update.message.reply_text(top_message, parse_mode='HTML')
            except Exception as e:
                await update.message.reply_text(f"❌ Error: {str(e)}")
        else:
            await update.message.reply_text("❌ Scanner tidak tersedia")
    
    async def cmd_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk /price [kode] - Cek harga saham"""
        if not context.args:
            await update.message.reply_text(
                "❌ Masukkan kode saham!\n\nContoh: /price BBCA\n/price ASII\n/price TLKM"
            )
            return
        
        symbol = context.args[0].upper()
        if not symbol.endswith('.JK'):
            symbol_full = f"{symbol}.JK"
        else:
            symbol_full = symbol
        
        await update.message.reply_text(f"💰 Mencari harga {symbol}...")
        
        if self.market_service:
            try:
                data = self.market_service.fetch_data(symbol_full, period="1d", interval="1d")
                if data is not None and not data.empty:
                    current_price = data['Close'].iloc[-1]
                    
                    # Hitung perubahan 1 jam
                    change_1h = 0
                    if len(data) > 12:
                        price_1h_ago = data['Close'].iloc[-12]
                        change_1h = ((current_price - price_1h_ago) / price_1h_ago) * 100
                    
                    price_message = f"""
<b>💰 {symbol}</b>

<b>Harga Terkini:</b> Rp {current_price:,.0f}
<b>Perubahan 1 jam:</b> {change_1h:+.2f}%
<b>📅 {datetime.now().strftime('%H:%M:%S')}</b>

💡 Ketik /signal {symbol} untuk analisis lengkap
                    """
                    await update.message.reply_text(price_message, parse_mode='HTML')
                else:
                    await update.message.reply_text(f"❌ Data untuk {symbol} tidak ditemukan")
            except Exception as e:
                await update.message.reply_text(f"❌ Error: {str(e)}")
        else:
            await update.message.reply_text("❌ Market service tidak tersedia")
    
    async def cmd_signal(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk /signal [kode] - Analisis sinyal saham"""
        if not context.args:
            await update.message.reply_text(
                "❌ Masukkan kode saham!\n\nContoh: /signal BBCA\n/signal ASII"
            )
            return
        
        symbol = context.args[0].upper()
        if not symbol.endswith('.JK'):
            symbol_full = f"{symbol}.JK"
        else:
            symbol_full = symbol
        
        await update.message.reply_text(f"📊 Menganalisis {symbol}... Mohon tunggu...")
        
        if self.screener and self.market_service:
            try:
                # Ambil data
                data = self.market_service.fetch_data(symbol_full, period="1mo", interval="1d")
                if data is None or data.empty:
                    await update.message.reply_text(f"❌ Data untuk {symbol} tidak ditemukan")
                    return
                
                # Analisis
                buy_analysis = self.screener.analyze_buy_potential(data, symbol_full)
                current_price = data['Close'].iloc[-1]
                
                # Format pesan
                signal_message = f"""
<b>📊 ANALISIS {symbol}</b>
{'=' * 30}

<b>💰 Harga:</b> Rp {current_price:,.0f}

<b>🟢 POTENSI BELI:</b>
├ Score: {buy_analysis['score']}/100
├ Status: {buy_analysis['strength']}
└ Alasan:
{self._format_reasons(buy_analysis.get('reasons', []))}

<b>📈 Indikator Teknikal:</b>
{self._format_indicators(buy_analysis.get('indicators', {}))}

<b>💡 Rekomendasi:</b>
{f'✅ LAYAK BELI (Score {buy_analysis["score"]}/100)' if buy_analysis['score'] >= 65 else f'👀 PANTAU (Score {buy_analysis["score"]}/100)' if buy_analysis['score'] >= 50 else '💤 HOLD / TUNGGU'}

⚠️ Lakukan riset mandiri sebelum bertransaksi
                """
                await update.message.reply_text(signal_message, parse_mode='HTML')
                
            except Exception as e:
                await update.message.reply_text(f"❌ Error: {str(e)}")
        else:
            await update.message.reply_text("❌ Service tidak tersedia")
    
    async def cmd_portfolio(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk /portfolio - Lihat portfolio paper trading"""
        if self.portfolio:
            try:
                # Coba dapatkan data portfolio
                current_prices = {}
                for symbol in self.portfolio.positions.keys():
                    data = self.market_service.fetch_data(symbol, period="1d", interval="1d")
                    if data is not None:
                        current_prices[symbol] = data['Close'].iloc[-1]
                
                summary = self.portfolio.get_performance_metrics(current_prices)
                
                portfolio_message = f"""
<b>📊 PAPER TRADING PORTFOLIO</b>
{'=' * 30}

<b>💰 Modal Awal:</b> Rp {summary.get('initial_capital', 0):,.0f}
<b>💵 Nilai Sekarang:</b> Rp {summary.get('current_value', 0):,.0f}
<b>📈 Total Return:</b> {summary.get('total_return', 0):+.2f}%
<b>💸 Total P&L:</b> Rp {summary.get('total_pnl', 0):+,.0f}
<b>🎯 Win Rate:</b> {summary.get('win_rate', 0):.1f}%
<b>📊 Total Trades:</b> {summary.get('total_trades', 0)}

💡 Ketik /scan untuk scan market
                """
                await update.message.reply_text(portfolio_message, parse_mode='HTML')
            except Exception as e:
                await update.message.reply_text(f"❌ Portfolio belum aktif: {str(e)}")
        else:
            await update.message.reply_text("❌ Paper trading belum diaktifkan. Jalankan paper trading mode dulu.")
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk pesan teks biasa (bukan command)"""
        text = update.message.text.lower()
        
        # Deteksi jika user mengirim kode saham langsung
        common_stocks = ['bbca', 'asii', 'tlkm', 'bbri', 'bmri', 'bnli', 'adro', 'goto']
        
        if text in common_stocks:
            # Otomatis panggil /price
            context.args = [text.upper()]
            await self.cmd_price(update, context)
        else:
            await update.message.reply_text(
                f"Halo! Saya tidak mengerti perintah '{text}'.\n\n"
                f"Ketik /help untuk melihat daftar perintah yang tersedia."
            )
    
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk error"""
        logger.error(f"Telegram error: {context.error}")
        if update and update.effective_message:
            await update.effective_message.reply_text("❌ Terjadi kesalahan. Silakan coba lagi.")
    
    def _format_scan_summary(self, results: Dict) -> str:
        """Format hasil scan untuk Telegram"""
        buy_list = []
        for symbol, data in results.items():
            buy_score = data.get('buy', {}).get('score', 0)
            if buy_score >= 65:
                buy_list.append({
                    'symbol': symbol.replace('.JK', ''),
                    'price': data['price'],
                    'score': buy_score
                })
        
        if buy_list:
            buy_list.sort(key=lambda x: x['score'], reverse=True)
            message = "🔍 <b>HASIL SCAN MARKET</b>\n\n"
            message += "<b>🟢 LAYAK BELI:</b>\n"
            for item in buy_list[:5]:
                message += f"• {item['symbol']} - Rp {item['price']:,.0f} (Score: {item['score']}/100)\n"
        else:
            message = "🔍 <b>HASIL SCAN MARKET</b>\n\n"
            message += "⚠️ Tidak ada saham dengan sinyal kuat saat ini.\n\n"
            message += "💡 Ketik /top untuk melihat top 10 saham terbaik."
        
        return message
    
    def _format_top_stocks(self, results: Dict) -> str:
        """Format top 10 stocks"""
        ranking = []
        for symbol, data in results.items():
            ranking.append({
                'symbol': symbol.replace('.JK', ''),
                'price': data['price'],
                'score': data.get('buy', {}).get('score', 0)
            })
        
        ranking.sort(key=lambda x: x['score'], reverse=True)
        
        message = "🏆 <b>TOP 10 SAHAM TERBAIK</b>\n\n"
        for i, item in enumerate(ranking[:10], 1):
            message += f"{i}. <b>{item['symbol']}</b>\n"
            message += f"   💰 Rp {item['price']:,.0f} | Score: {item['score']}/100\n"
        
        return message
    
    def _format_reasons(self, reasons: list) -> str:
        if not reasons:
            return "   - Tidak ada alasan spesifik\n"
        return "\n".join([f"   ✓ {r[:40]}" for r in reasons[:3]])
    
    def _format_indicators(self, indicators: dict) -> str:
        lines = []
        if indicators.get('rsi'):
            lines.append(f"├ RSI: {indicators['rsi']:.1f}")
        if indicators.get('ema_fast') and indicators.get('ema_slow'):
            lines.append(f"├ EMA: {indicators['ema_fast']:.0f} / {indicators['ema_slow']:.0f}")
        return "\n".join(lines) if lines else "├ Data tidak tersedia"
    
    def start(self):
        """Start the bot"""
        if self.application:
            self.is_running = True
            logger.info("Starting Telegram Bot...")
            self.application.run_polling(allowed_updates=Update.ALL_TYPES)
    
    def stop(self):
        """Stop the bot"""
        self.is_running = False
        if self.application:
            self.application.stop()
            logger.info("Telegram Bot stopped")