"""
Simple ML predictor using scikit-learn
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from typing import Dict, Tuple, Optional

from utils.logger import get_logger

logger = get_logger()

class SimplePredictor:
    """
    Simple ML model for price direction prediction
    Uses Random Forest for feature importance
    """
    
    def __init__(self):
        self.model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.scaler = StandardScaler()
        self.is_trained = False
    
    def create_features(self, data: pd.DataFrame, lookback: int = 10) -> pd.DataFrame:
        """Create features for ML model"""
        df = data.copy()
        
        # Price-based features
        df['returns'] = df['Close'].pct_change()
        df['log_returns'] = np.log(df['Close'] / df['Close'].shift(1))
        
        # Moving averages
        df['sma_5'] = df['Close'].rolling(5).mean()
        df['sma_10'] = df['Close'].rolling(10).mean()
        df['sma_20'] = df['Close'].rolling(20).mean()
        
        # Price relative to moving averages
        df['price_to_sma5'] = df['Close'] / df['sma_5'] - 1
        df['price_to_sma10'] = df['Close'] / df['sma_10'] - 1
        df['price_to_sma20'] = df['Close'] / df['sma_20'] - 1
        
        # Volatility
        df['volatility'] = df['returns'].rolling(10).std()
        
        # Volume features
        df['volume_change'] = df['Volume'].pct_change()
        df['volume_ma'] = df['Volume'].rolling(10).mean()
        df['volume_ratio'] = df['Volume'] / df['volume_ma']
        
        # Lagged features
        for lag in range(1, lookback + 1):
            df[f'return_lag_{lag}'] = df['returns'].shift(lag)
            df[f'volume_lag_{lag}'] = df['volume_ratio'].shift(lag)
        
        # Target: next day return
        df['target'] = df['returns'].shift(-1)
        
        # Drop NaN
        df = df.dropna()
        
        return df
    
    def train(self, data: pd.DataFrame):
        """Train the model"""
        logger.info("Training ML model...")
        
        # Create features
        df = self.create_features(data)
        
        # Define features
        feature_cols = [col for col in df.columns if col not in ['target', 'Close', 'Open', 'High', 'Low', 'Volume']]
        
        X = df[feature_cols].values
        y = df['target'].values
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train model
        self.model.fit(X_train_scaled, y_train)
        
        # Evaluate
        train_score = self.model.score(X_train_scaled, y_train)
        test_score = self.model.score(X_test_scaled, y_test)
        
        self.is_trained = True
        
        logger.info(f"ML Model trained - R² Train: {train_score:.4f}, R² Test: {test_score:.4f}")
        
        # Feature importance
        feature_importance = pd.DataFrame({
            'feature': feature_cols,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        logger.info(f"Top 5 features:\n{feature_importance.head(5)}")
        
        return {
            'train_score': train_score,
            'test_score': test_score,
            'feature_importance': feature_importance.head(10).to_dict('records')
        }
    
    def predict(self, data: pd.DataFrame) -> Dict:
        """Predict next day direction"""
        if not self.is_trained:
            logger.warning("Model not trained yet")
            return {'direction': 'UNKNOWN', 'confidence': 0}
        
        # Create features for latest data
        df = self.create_features(data)
        
        if df.empty:
            return {'direction': 'UNKNOWN', 'confidence': 0}
        
        # Get latest row
        latest = df.iloc[-1:].copy()
        
        # Select feature columns
        feature_cols = [col for col in df.columns if col not in ['target', 'Close', 'Open', 'High', 'Low', 'Volume']]
        X_latest = self.scaler.transform(latest[feature_cols].values)
        
        # Predict
        predicted_return = self.model.predict(X_latest)[0]
        
        # Determine direction
        if predicted_return > 0.005:  # > 0.5% predicted gain
            direction = 'UP'
            confidence = min(abs(predicted_return) * 10, 0.8)  # Cap at 80%
        elif predicted_return < -0.005:  # < -0.5% predicted loss
            direction = 'DOWN'
            confidence = min(abs(predicted_return) * 10, 0.8)
        else:
            direction = 'NEUTRAL'
            confidence = 0.3
        
        return {
            'direction': direction,
            'confidence': confidence,
            'predicted_return': predicted_return,
            'signal': 'BUY' if direction == 'UP' else ('SELL' if direction == 'DOWN' else 'HOLD')
        }
    
    def predict_with_ensemble(self, data: pd.DataFrame, strategies: dict) -> Dict:
        """
        Combine ML prediction with technical strategies
        """
        ml_prediction = self.predict(data)
        
        # Get technical signals
        tech_signal = strategies.get('combined_signal', 'HOLD')
        
        # Weighted voting
        signal_weights = {'BUY': 1, 'STRONG_BUY': 2, 'HOLD': 0, 'SELL': -1, 'STRONG_SELL': -2}
        
        ml_score = signal_weights.get(ml_prediction.get('signal', 'HOLD'), 0)
        tech_score = signal_weights.get(tech_signal, 0)
        
        # Weight: 60% technical, 40% ML
        combined_score = (tech_score * 0.6) + (ml_score * 0.4)
        
        # Convert back to signal
        if combined_score >= 1.5:
            final_signal = 'STRONG_BUY'
        elif combined_score >= 0.5:
            final_signal = 'BUY'
        elif combined_score <= -1.5:
            final_signal = 'STRONG_SELL'
        elif combined_score <= -0.5:
            final_signal = 'SELL'
        else:
            final_signal = 'HOLD'
        
        return {
            'ml_prediction': ml_prediction,
            'technical_signal': tech_signal,
            'combined_signal': final_signal,
            'combined_score': combined_score
        }