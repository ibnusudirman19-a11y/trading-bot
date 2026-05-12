"""
Simple Web Dashboard - Minimal & Fast
Run with: python simple_web.py
"""
from flask import Flask, send_file, jsonify
import pandas as pd
from datetime import datetime
from pathlib import Path

app = Flask(__name__)
DATA_DIR = Path(__file__).parent / "data"

@app.route('/')
def home():
    """Landing page - langsung redirect ke dashboard"""
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Trading Bot Dashboard</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                padding: 20px;
                min-height: 100vh;
            }
            .container { max-width: 1400px; margin: 0 auto; }
            .header {
                background: white;
                padding: 20px;
                border-radius: 10px;
                margin-bottom: 20px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            }
            h1 { color: #667eea; margin-bottom: 10px; }
            .status { color: #28a745; font-weight: bold; }
            .grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 20px;
                margin-bottom: 20px;
            }
            .card {
                background: white;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            .card h3 {
                color: #667eea;
                margin-bottom: 15px;
                border-bottom: 2px solid #f0f0f0;
                padding-bottom: 10px;
            }
            table {
                width: 100%;
                border-collapse: collapse;
            }
            th, td {
                padding: 10px;
                text-align: left;
                border-bottom: 1px solid #f0f0f0;
            }
            th { background: #f8f9fa; }
            .buy { color: #28a745; font-weight: bold; }
            .sell { color: #dc3545; font-weight: bold; }
            .hold { color: #ffc107; font-weight: bold; }
            .refresh-btn {
                background: #667eea;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                cursor: pointer;
                margin-bottom: 20px;
            }
            .refresh-btn:hover { background: #5a67d8; }
            .timestamp { color: #6c757d; font-size: 12px; margin-top: 10px; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🤖 Trading Bot Dashboard</h1>
                <p>Status: <span class="status" id="status">● Online</span></p>
                <p>Last Update: <span id="timestamp">-</span></p>
            </div>
            
            <button class="refresh-btn" onclick="refreshData()">🔄 Refresh Data</button>
            
            <div class="grid">
                <div class="card">
                    <h3>📊 Market Overview</h3>
                    <div id="market-data">Loading...</div>
                </div>
                
                <div class="card">
                    <h3>🔔 Latest Signals</h3>
                    <div id="signals-data">Loading...</div>
                </div>
            </div>
        </div>
        
        <script>
            async function refreshData() {
                await Promise.all([
                    fetchMarketData(),
                    fetchSignals()
                ]);
                document.getElementById('timestamp').innerText = new Date().toLocaleString();
            }
            
            async function fetchMarketData() {
                try {
                    const response = await fetch('/api/market_data');
                    const data = await response.json();
                    let html = '<table><tr><th>Symbol</th><th>Price</th><th>Change</th></tr>';
                    for (const [symbol, info] of Object.entries(data)) {
                        const changeClass = info.change >= 0 ? 'buy' : 'sell';
                        const changeSign = info.change >= 0 ? '▲' : '▼';
                        html += `<tr>
                            <td><strong>${symbol}</strong></td>
                            <td>${formatPrice(symbol, info.price)}</td>
                            <td class="${changeClass}">${changeSign} ${Math.abs(info.change).toFixed(2)}%</td>
                        </tr>`;
                    }
                    html += '</table>';
                    document.getElementById('market-data').innerHTML = html;
                } catch(e) {
                    document.getElementById('market-data').innerHTML = '<p>Error loading data</p>';
                }
            }
            
            async function fetchSignals() {
                try {
                    const response = await fetch('/api/latest_signals');
                    const data = await response.json();
                    if (data.length === 0) {
                        document.getElementById('signals-data').innerHTML = '<p>No signals yet. Run a scan first.</p>';
                        return;
                    }
                    let html = '<div style="max-height: 400px; overflow-y: auto;">';
                    for (const signal of data.slice(0, 10)) {
                        const signalClass = signal.signal.includes('BUY') ? 'buy' : (signal.signal.includes('SELL') ? 'sell' : 'hold');
                        html += `
                            <div style="padding: 10px; border-bottom: 1px solid #f0f0f0;">
                                <strong>${signal.symbol}</strong>
                                <span class="${signalClass}">${signal.signal}</span>
                                <div style="font-size: 12px; color: #666;">
                                    Price: ${formatPrice(signal.symbol, signal.price)} | Confidence: ${(signal.confidence * 100).toFixed(0)}%
                                </div>
                                <div style="font-size: 11px; color: #999;">${new Date(signal.timestamp).toLocaleString()}</div>
                            </div>
                        `;
                    }
                    html += '</div>';
                    document.getElementById('signals-data').innerHTML = html;
                } catch(e) {
                    document.getElementById('signals-data').innerHTML = '<p>Error loading signals</p>';
                }
            }
            
            function formatPrice(symbol, price) {
                if (symbol.includes('IDR') || symbol.includes('JK')) {
                    return 'Rp ' + price?.toLocaleString('id-ID');
                }
                return '$' + price?.toFixed(2);
            }
            
            refreshData();
            setInterval(refreshData, 30000);
        </script>
    </body>
    </html>
    '''

@app.route('/api/market_data')
def market_data():
    """API untuk data pasar"""
    try:
        from services.market_service import MarketService
        ms = MarketService()
        data = {}
        symbols = ['BBCA.JK', 'TLKM.JK', 'BBRI.JK', 'GC=F']
        
        for symbol in symbols:
            df = ms.fetch_data(symbol, period="1d", interval="1d")
            if df is not None and not df.empty:
                change = 0
                if len(df) > 1:
                    change = ((df['Close'].iloc[-1] - df['Close'].iloc[-2]) / df['Close'].iloc[-2]) * 100
                data[symbol] = {
                    'price': float(df['Close'].iloc[-1]),
                    'change': float(change)
                }
        return jsonify(data)
    except Exception as e:
        # Mock data if service unavailable
        return jsonify({
            'BBCA.JK': {'price': 9750, 'change': 0.5},
            'TLKM.JK': {'price': 4250, 'change': -0.2},
            'BBRI.JK': {'price': 5800, 'change': 1.2},
            'GC=F': {'price': 2050.50, 'change': 0.3}
        })

@app.route('/api/latest_signals')
def latest_signals():
    """API untuk sinyal terbaru"""
    signals_file = DATA_DIR / "trading_signals.csv"
    if signals_file.exists():
        df = pd.read_csv(signals_file)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        latest = df.sort_values('timestamp', ascending=False).head(20)
        return jsonify(latest.to_dict('records'))
    return jsonify([])

if __name__ == '__main__':
    print("="*50)
    print("🚀 Trading Bot Dashboard")
    print("="*50)
    print("📊 Open http://localhost:5000")
    print("🔴 Press CTRL+C to stop")
    print("="*50)
    app.run(debug=True, port=5000)