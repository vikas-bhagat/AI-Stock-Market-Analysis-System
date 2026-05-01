import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from datetime import datetime, timedelta
try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import LSTM, Dense, Dropout
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False
    print("TensorFlow not available. Using fallback/simulated predictions.")

from sklearn.preprocessing import MinMaxScaler

def prepare_data(df, forecast_out=1):
    """Common data preparation for all models."""
    if df is None or len(df) < 60:
        return None, None, None
        
    df_pred = df[['Close', 'Open', 'High', 'Low', 'Volume', 'MA20', 'MA50', 'RSI', 'MACD']].copy().dropna()
    df_pred['Target'] = df_pred['Close'].shift(-forecast_out)
    
    X = np.array(df_pred.drop(['Target'], axis=1))
    X_latest = X[-forecast_out:] # Data for future prediction
    X = X[:-forecast_out] # Training data
    
    y = np.array(df_pred['Target'])
    y = y[:-forecast_out]
    
    return X, y, X_latest

def train_lstm_logic(df, days=30):
    """
    Trains an LSTM model on the Close price sequence.
    """
    if not TF_AVAILABLE:
        return None
        
    if df is None or len(df) < 100:
        return None
    
    data = df['Close'].values.reshape(-1,1)
    scaler = MinMaxScaler(feature_range=(0,1))
    scaled_data = scaler.fit_transform(data)
    
    # Create sequences
    X, y = [], []
    for i in range(60, len(scaled_data)):
        X.append(scaled_data[i-60:i, 0])
        y.append(scaled_data[i, 0])
    
    X, y = np.array(X), np.array(y)
    X = np.reshape(X, (X.shape[0], X.shape[1], 1))
    
    model = Sequential([
        LSTM(units=50, return_sequences=True, input_shape=(X.shape[1], 1)),
        Dropout(0.2),
        LSTM(units=50, return_sequences=False),
        Dropout(0.2),
        Dense(units=25),
        Dense(units=1)
    ])
    
    model.compile(optimizer='adam', loss='mean_squared_error')
    model.fit(X, y, batch_size=32, epochs=2, verbose=0)
    
    # Predict next X days
    last_60_days = scaled_data[-60:]
    current_batch = last_60_days.reshape(1, 60, 1)
    
    predictions = []
    for _ in range(days):
        pred = model.predict(current_batch, verbose=0)
        predictions.append(scaler.inverse_transform(pred)[0][0])
        current_batch = np.append(current_batch[:,1:,:], pred.reshape(1,1,1), axis=1)
        
    return [round(float(p), 2) for p in predictions]

def train_and_predict(df, model_type='linear', forecast_days=[5, 10, 30]):
    """
    Trains specified model and generates predictions for multiple windows.
    model_type: 'linear' or 'rf' (Random Forest)
    """
    results = {}
    
    for days in forecast_days:
        X, y, X_latest = prepare_data(df, forecast_out=days)
        if X is None: continue
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        if model_type == 'rf':
            model = RandomForestRegressor(n_estimators=100, random_state=42)
        else:
            model = LinearRegression()
            
        model.fit(X_train, y_train)
        score = model.score(X_test, y_test)
        
        # Predict the value for 'days' ahead
        prediction = model.predict(X_latest)[0]
        results[days] = {
            "prediction": round(float(prediction), 2),
            "confidence": round(float(score * 100), 2)
        }
        
    return results

def get_actual_vs_predicted(df):
    """Generates data for Actual vs Predicted chart (Last 30 days)."""
    X, y, _ = prepare_data(df, forecast_out=1)
    if X is None: return [], []
    
    model = LinearRegression()
    model.fit(X, y)
    
    # Take last 30 known targets
    actuals = y[-30:].tolist()
    # Predict on the corresponding inputs
    preds = model.predict(X[-30:]).tolist()
    
    return [round(a, 2) for a in actuals], [round(p, 2) for p in preds]
