import sys
import os

# Mock flask stuff to test logic
class MockUser:
    id = 1
    username = 'testuser'

def test_dashboard_logic():
    from data_fetch import fetch_stock_data
    from analysis import calculate_indicators, generate_signals, get_performance_summary
    from ai_prediction import train_and_predict, get_actual_vs_predicted, train_lstm_logic
    
    symbol = 'TCS.NS'
    print(f"--- testing with {symbol} ---")
    
    df = fetch_stock_data(symbol)
    if df is None:
        print("FAIL: Data acquisition failed")
        return
    
    print(f"Data fetched: {len(df)} rows")
    
    df = calculate_indicators(df)
    summary = get_performance_summary(df)
    signal = generate_signals(df)
    
    print("Indicators calculated")
    print(f"Current Price: {summary['current_price']}, Signal: {signal}")
    
    print("Training Linear and RF models...")
    lr_results = train_and_predict(df, model_type='linear')
    rf_results = train_and_predict(df, model_type='rf')
    print("ML models trained")
    
    print("Training LSTM (could be slow)...")
    lstm_results = train_lstm_logic(df, days=1)
    print(f"LSTM Results: {lstm_results}")
    
    print("Checking chart data...")
    actuals, preds = get_actual_vs_predicted(df)
    print(f"Actuals len: {len(actuals)}, Preds len: {len(preds)}")
    
    print("Logic TEST PASSED (No crashes)")

if __name__ == "__main__":
    # Add current dir to path
    sys.path.append(os.getcwd())
    test_dashboard_logic()
