def _send_telegram_summary(self, results: Dict):
    """Kirim summary ke Telegram dengan data 1 jam"""
    try:
        from services.telegram_service import TelegramService
        telegram = TelegramService()
        
        if not telegram.enabled:
            return
        
        # Hitung perubahan 1 jam
        print("\n📊 Menghitung perubahan harga 1 jam kebelakang...")
        price_changes = self.calculate_all_1h_changes(interval="5m")
        
        # Kirim report lengkap
        telegram.send_screener_report(results, price_changes)
        
        # Kirim alert terpisah untuk sinyal kuat
        for symbol, data in results.items():
            buy_score = data['buy']['score']
            sell_score = data['sell']['score']
            
            if buy_score >= 75:
                change_data = price_changes.get(symbol, {})
                telegram.send_alert_with_1h_change(
                    symbol=data.get('symbol', symbol),
                    signal="STRONG BUY",
                    price=data['price'],
                    change_percent_1h=change_data.get('change_percent_1h', 0),
                    change_abs_1h=change_data.get('change_abs_1h', 0),
                    reason=data['buy']['reasons'][0] if data['buy']['reasons'] else "Multiple indicators aligned",
                    name=data.get('name', '')
                )
            elif sell_score >= 65:
                change_data = price_changes.get(symbol, {})
                telegram.send_alert_with_1h_change(
                    symbol=data.get('symbol', symbol),
                    signal="STRONG SELL",
                    price=data['price'],
                    change_percent_1h=change_data.get('change_percent_1h', 0),
                    change_abs_1h=change_data.get('change_abs_1h', 0),
                    reason=data['sell']['reasons'][0] if data['sell']['reasons'] else "Multiple indicators bearish",
                    name=data.get('name', '')
                )
        
        print("✅ Telegram report sent with 1-hour price changes")
    except Exception as e:
        logger.error(f"Error sending Telegram summary: {str(e)}")