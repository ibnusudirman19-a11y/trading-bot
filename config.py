"""
Configuration file for Trading Bot
Daftar lengkap saham Indonesia (IDX80 + LQ45)
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base directories
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
CHARTS_DIR = BASE_DIR / "charts"
REPORTS_DIR = BASE_DIR / "reports"
BACKUPS_DIR = BASE_DIR / "backups"

# Create directories
for dir_path in [DATA_DIR, LOGS_DIR, CHARTS_DIR, REPORTS_DIR, BACKUPS_DIR]:
    dir_path.mkdir(exist_ok=True)

# ============================================
# TELEGRAM CONFIGURATION
# ============================================
TELEGRAM_BOT_TOKEN = "8733522950:AAGt3ZBJmh9RwbSDOerFrqzQYLyTCJ7eVXw"
TELEGRAM_CHAT_ID = "7229539933"
# ============================================
# ALL INDONESIAN STOCKS - IDX80 (May 2026)
# Source: Bursa Efek Indonesia periode 4 Mei - 31 Juli 2026
# ============================================

# TIER 1: IDX80 (80 most liquid stocks)
IDX80_STOCKS = {
    # Energy & Mining (25 stocks)
    "AADI.JK": "Adaro Andalan Indonesia",
    "ADMR.JK": "Adaro Minerals Indonesia",
    "ADRO.JK": "Alamtri Resources Indonesia",
    "AKRA.JK": "AKR Corporindo",
    "BRMS.JK": "Bumi Resources Minerals",
    "BUMI.JK": "Bumi Resources",
    "BRPT.JK": "Barito Pacific",
    "CUAN.JK": "Petrindo Jaya Kreasi",
    "DEWA.JK": "Darma Henwa",
    "ELSA.JK": "Elnusa",
    "ENRG.JK": "Energi Mega Persada",
    "ESSA.JK": "Essa Industries Indonesia",
    "HRUM.JK": "Harum Energy",
    "INCO.JK": "Vale Indonesia",
    "INDY.JK": "Indika Energy",
    "ITMG.JK": "Indo Tambangraya Megah",
    "MBMA.JK": "Merdeka Battery Materials",
    "MDKA.JK": "Merdeka Copper Gold",
    "MEDC.JK": "Medco Energi Internasional",
    "PGAS.JK": "Perusahaan Gas Negara",
    "PGEO.JK": "Pertamina Geothermal Energy",
    "PTBA.JK": "Bukit Asam",
    "PTRO.JK": "Petrosea",
    "RAJA.JK": "Rukun Raharja",
    "RATU.JK": "Petrokimia Gresik",
    
    # Banking & Financials (7 stocks)
    "ARTO.JK": "Bank Jago",
    "BBCA.JK": "Bank Central Asia",
    "BBNI.JK": "Bank Negara Indonesia",
    "BBRI.JK": "Bank Rakyat Indonesia",
    "BBTN.JK": "Bank Tabungan Negara",
    "BMRI.JK": "Bank Mandiri",
    "PNLF.JK": "Panin Financial",
    
    # Property & Real Estate (10 stocks)
    "BKSL.JK": "Sentul City",
    "BSDE.JK": "Bumi Serpong Damai",
    "CBDK.JK": "Bangun Kosambi Sukses",
    "CTRA.JK": "Ciputra Development",
    "KIJA.JK": "Kawasan Industri Jababeka",
    "KPIG.JK": "MNC Land",
    "PANI.JK": "Pantai Indah Kapuk Dua",
    "PWON.JK": "Pakuwon Jati",
    "SMRA.JK": "Summarecon Agung",
    "SSIA.JK": "Surya Semesta Internusa",
    
    # Consumer Goods (16 stocks)
    "ACES.JK": "Ace Hardware Indonesia",
    "AMRT.JK": "Sumber Alfaria Trijaya",
    "CMRY.JK": "Cisarua Mountain Dairy",
    "CPIN.JK": "Charoen Pokphand Indonesia",
    "ERAA.JK": "Erajaya Swasembada",
    "GGRM.JK": "Gudang Garam",
    "HRTA.JK": "Hartadinata Abadi",
    "ICBP.JK": "Indofood CBP Sukses Makmur",
    "INDF.JK": "Indofood Sukses Makmur",
    "JPFA.JK": "Japfa Comfeed Indonesia",
    "MAPA.JK": "Map Aktif Adiperkasa",
    "MAPI.JK": "Mitra Adiperkasa",
    "MYOR.JK": "Mayora Indah",
    "SIDO.JK": "Sido Muncul",
    "TAPG.JK": "Triputra Agro Persada",
    "UNVR.JK": "Unilever Indonesia",
    
    # Basic Materials & Industrials (6 stocks)
    "AMMN.JK": "Amman Mineral Internasional",
    "ANTM.JK": "Aneka Tambang",
    "INKP.JK": "Indah Kiat Pulp & Paper",
    "INTP.JK": "Indocement Tunggal Prakarsa",
    "SMGR.JK": "Semen Indonesia",
    "TPIA.JK": "Chandra Asri Pacific",
    
    # Infrastructure & Telecom (7 stocks)
    "EXCL.JK": "XL Axiata",
    "GOTO.JK": "GoTo Gojek Tokopedia",
    "ISAT.JK": "Indosat",
    "JSMR.JK": "Jasa Marga",
    "TLKM.JK": "Telkom Indonesia",
    "TOWR.JK": "Sarana Menara Nusantara",
    "WIFI.JK": "Solusi Sinergi Digital",
    
    # Others (7 stocks)
    "ASII.JK": "Astra International",
    "BUKA.JK": "Bukalapak",
    "EMTK.JK": "Elang Mahkota Teknologi",
    "HEAL.JK": "Medikaloka Hermina",
    "KLBF.JK": "Kalbe Farma",
    "MIKA.JK": "Mitra Keluarga Karyasehat",
    "SCMA.JK": "Surya Citra Media",
}

# TIER 2: LQ45 Additional stocks (beyond IDX80)
LQ45_ADDITIONAL = {
    "AGII.JK": "Astra Graphia",
    "BREN.JK": "Barito Renewables Energy",
    "DSSA.JK": "Dian Swastatika Sentosa",
    "NCKL.JK": "Trimegah Bangun Persada",
    "PTPP.JK": "PP Presisi",
    "SGRO.JK": "Sampoerna Agro",
    "SMMA.JK": "Sinarmas Multiartha",
    "TBIG.JK": "Tower Bersama Infrastructure",
    "TKIM.JK": "Pabrik Kertas Tjiwi Kimia",
    "WSKT.JK": "Waskita Karya",
}

# TIER 3: Saham Populer Tambahan
EXTRA_STOCKS = {
    "APLN.JK": "Agung Podomoro Land",
    "BIRD.JK": "Blue Bird",
    "CAMP.JK": "Campina Ice Cream",
    "DMMX.JK": "Digital Mediatama Maxima",
    "FMII.JK": "Fortune Mate Indonesia",
    "GPDR.JK": "Gudang Garam",
    "INOV.JK": "Inovasi Teknologi",
    "LEAD.JK": "Logindo Samudramakmur",
    "MPMX.JK": "Mitra Pinasthika Mulia",
    "POLY.JK": "Asia Pacific Fibers",
    "PZZA.JK": "Sarimelati Kencana",
    "REAL.JK": "Repower Asia Indonesia",
    "RISE.JK": "Jaya Sukses Makmur",
    "SKLT.JK": "Sekar Laut",
    "SONA.JK": "Sona Topas Tourism",
    "TOTL.JK": "Total Bangun Persada",
    "UANG.JK": "Pakuan",
    "VICI.JK": "Victoria Investama",
    "WOMF.JK": "Wahana Ottomitra Multiartha",
    "ZINC.JK": "Kapuas Prima Coal",
}

# Combine watchlist
WATCHLIST = {
    "tier1_idx80": IDX80_STOCKS,
    "tier2_lq45": LQ45_ADDITIONAL,
    "tier3_extra": EXTRA_STOCKS,
}

# ============================================
# DAFTAR SINGKAT UNTUK FAST SCAN (30 Saham Top)
# ============================================
FAST_SCAN_STOCKS = {
    "BBCA.JK": "Bank Central Asia",
    "BBRI.JK": "Bank Rakyat Indonesia",
    "BMRI.JK": "Bank Mandiri",
    "BBNI.JK": "Bank Negara Indonesia",
    "TLKM.JK": "Telkom Indonesia",
    "ASII.JK": "Astra International",
    "ADRO.JK": "Alamtri Resources",
    "ICBP.JK": "Indofood CBP",
    "INDF.JK": "Indofood Sukses",
    "UNVR.JK": "Unilever Indonesia",
    "CPIN.JK": "Charoen Pokphand",
    "MYOR.JK": "Mayora Indah",
    "KLBF.JK": "Kalbe Farma",
    "GOTO.JK": "GoTo Gojek",
    "BREN.JK": "Barito Renewables",
    "AMMN.JK": "Amman Mineral",
    "MDKA.JK": "Merdeka Copper",
    "BRPT.JK": "Barito Pacific",
    "TPIA.JK": "Chandra Asri",
    "INCO.JK": "Vale Indonesia",
    "ITMG.JK": "Tambangraya",
    "PTBA.JK": "Bukit Asam",
    "PGAS.JK": "Perusahaan Gas",
    "EXCL.JK": "XL Axiata",
    "ISAT.JK": "Indosat",
    "JSMR.JK": "Jasa Marga",
    "BSDE.JK": "Bumi Serpong",
    "CTRA.JK": "Ciputra",
    "PWON.JK": "Pakuwon Jati",
    "ACES.JK": "Ace Hardware",
}

# ============================================
# TRADING PARAMETERS
# ============================================
TIMEFRAMES = {
    "1m": "1m",
    "5m": "5m",
    "15m": "15m",
    "1h": "1h",
    "1d": "1d"
}

DEFAULT_TIMEFRAME = "1d"
SCAN_INTERVAL_MINUTES = 15

# Scan Configuration
SCAN_TIER1_ONLY = False  # If True, hanya scan IDX80
SCAN_WITH_GOLD = True     # Sertakan emas dalam scan
SCAN_CRYPTO = False       # Sertakan crypto (BTC, ETH)

# ============================================
# INDICATOR PARAMETERS
# ============================================
RSI_PERIOD = 14
RSI_OVERBOUGHT = 70
RSI_OVERSOLD = 30
EMA_FAST = 9
EMA_SLOW = 21
MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9

# ============================================
# PAPER TRADING
# ============================================
INITIAL_CAPITAL = 10_000_000
MAX_POSITIONS = 5
RISK_PER_TRADE = 0.02  # 2% risk per trade

# ============================================
# CSV FILES
# ============================================
CSV_FILENAME = DATA_DIR / "trading_signals.csv"
SCREENER_FILENAME = DATA_DIR / "screener_results.csv"

# ============================================
# LOGGING
# ============================================
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# ============================================
# PRINT CONFIG SUMMARY
# ============================================
if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════════════════╗
    ║                     CONFIGURATION LOADED                         ║
    ╠══════════════════════════════════════════════════════════════════╣
    ║  📊 IDX80 Stocks: {idx80} stocks                                 ║
    ║  📊 LQ45 Additional: {lq45} stocks                               ║
    ║  📊 Extra Stocks: {extra} stocks                                 ║
    ║  📊 Fast Scan: {fast} stocks                                     ║
    ║  ⏰ Scan Interval: {interval} minutes                            ║
    ║  💰 Initial Capital: Rp {capital:,.0f}                           ║
    ║  📈 Risk per trade: {risk:.1%}                                   ║
    ║  🤖 Telegram: {telegram}                                         ║
    ╚══════════════════════════════════════════════════════════════════╝
    """.format(
        idx80=len(IDX80_STOCKS),
        lq45=len(LQ45_ADDITIONAL),
        extra=len(EXTRA_STOCKS),
        fast=len(FAST_SCAN_STOCKS),
        interval=SCAN_INTERVAL_MINUTES,
        capital=INITIAL_CAPITAL,
        risk=RISK_PER_TRADE,
        telegram="✅ Enabled" if TELEGRAM_BOT_TOKEN and TELEGRAM_BOT_TOKEN != "" else "❌ Disabled"
    ))