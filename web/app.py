"""
Simple Web Dashboard for Trading Bot
"""
from flask import Flask, render_template, jsonify
from flask_cors import CORS
import pandas as pd
from datetime import datetime
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Import config
from config import DATA_DIR, WATCHLIST

app = Flask(__name__)
CORS(app)

# Try to import market service (optional)
try:
    from services.market_service import MarketService
    market_service = MarketService()
    HAS_MARKET_SERVICE = True
except ImportError:
    HAS_MARKET_SERVICE = False
    print("⚠️ MarketService not available - using mock data")

@app.route('/')
def index():
    """Main dashboard"""
    return render_template('dashboard.html')

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'timestamp': datetime.now().isoformat(),
        'services': {
            'market_service': HAS_MARKET_SERVICE
        }
    })

@app.route('/api/watchlist')
def get_watchlist():
    """Get watchlist symbols"""
    all_symbols = []
    for category in WATCHLIST.values():
        all_symbols.extend(category.keys())
    return jsonify({'symbols': all_symbols, 'watchlist': WATCHLIST})

@app.route('/api/market_data')
def get_market_data():
    """Get market data for all symbols"""
    data = {}
    
    if HAS_MARKET_SERVICE:
        try:
            for category in WATCHLIST.values():
                for symbol, name in category.items():
                    df = market_service.fetch_data(symbol, period="1d", interval="1d")
                    if df is not None and not df.empty:
                        data[symbol] = {
                            'name': name,
                            'price': float(df['Close'].iloc[-1]),
                            'change': 0,
                            'volume': float(df['Volume'].iloc[-1]) if 'Volume' in df.columns else 0
                        }
                        if len(df) > 1:
                            data[symbol]['change'] = float(((df['Close'].iloc[-1] - df['Close'].iloc[-2]) / df['Close'].iloc[-2]) * 100)
        except Exception as e:
            print(f"Error fetching market data: {e}")
            # Fallback to mock data
            return get_mock_data()
    else:
        return get_mock_data()
    
    return jsonify(data)

def get_mock_data():
    """Return mock data for testing"""
    return jsonify({
        'BBCA.JK': {'name': 'Bank Central Asia', 'price': 9750, 'change': 0.5, 'volume': 1000000},
        'TLKM.JK': {'name': 'Telkom Indonesia', 'price': 4250, 'change': -0.2, 'volume': 2000000},
        'BBRI.JK': {'name': 'Bank Rakyat Indonesia', 'price': 5800, 'change': 1.2, 'volume': 1500000},
        'GC=F': {'name': 'Gold Futures', 'price': 2050.50, 'change': 0.3, 'volume': 50000},
        'XAUUSD=X': {'name': 'Gold Spot', 'price': 2052.30, 'change': 0.4, 'volume': 0}
    })

@app.route('/api/latest_signals')
def get_latest_signals():
    """Get latest trading signals from CSV"""
    signals_file = DATA_DIR / "trading_signals.csv"
    
    if signals_file.exists():
        try:
            df = pd.read_csv(signals_file)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            latest = df.sort_values('timestamp', ascending=False).head(20)
            return jsonify(latest.to_dict('records'))
        except Exception as e:
            print(f"Error reading signals: {e}")
    
    return jsonify([])

if __name__ == '__main__':
    print("="*50)
    print("🚀 Trading Bot Web Dashboard")
    print("="*50)
    print(f"📊 Watchlist: {sum(len(cat) for cat in WATCHLIST.values())} assets")
    print(f"📡 Market Service: {'✅ Available' if HAS_MARKET_SERVICE else '❌ Using mock data'}")
    print(f"🌐 Open http://localhost:5000")
    print("="*50)
    app.run(debug=True, host='0.0.0.0', port=5000)