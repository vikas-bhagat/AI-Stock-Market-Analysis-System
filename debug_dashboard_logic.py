import sys
import os

# Add current dir to sys.path for imports
sys.path.append(os.getcwd())

from flask import Flask
from flask_login import current_user
import app as my_app
from db_manager import DBManager
from data_fetch import fetch_latest_price, fetch_stock_data, resolve_symbol
from analysis import calculate_indicators, generate_signals, get_performance_summary, predict_risk_reversal
from ai_prediction import train_and_predict, get_actual_vs_predicted
from profit_loss import calculate_unrealized_pnl

def debug_dashboard():
    print("Simulating dashboard logic...")
    db = DBManager('database.db')
    symbol = 'RELIANCE.NS'
    user_id = 1 # Assuming diagnose_user or similar exists
    
    try:
        # Phase 1: Data
        resolved_sym, df = resolve_symbol(symbol)
        if df is None: df = fetch_stock_data(symbol)
        
        df = calculate_indicators(df)
        summary = get_performance_summary(df)
        signal = generate_signals(df)
        
        print("Analysis complete.")
        
        # Phase 2: AI
        lr_results = train_and_predict(df, model_type='linear')
        rf_results = train_and_predict(df, model_type='rf')
        
        # Phase 3: Risk
        is_risk, risk_reason = predict_risk_reversal(df, symbol=symbol)
        print("Risk analysis complete.")
        
        # Phase 4: Portfolio (THE SUSPECT)
        holdings_df = db.get_portfolio_as_dataframe(user_id)
        holdings = holdings_df.to_dict('records')
        curr_prices = {}
        for h in holdings:
            sym = h['symbol']
            p = fetch_latest_price(sym)
            curr_prices[sym] = p if p else h['average_price']
            
        print(f"Calculated {len(curr_prices)} prices.")
        pnl_data = calculate_unrealized_pnl(holdings, curr_prices)
        portfolio_summary = pnl_data['summary']
        print("Portfolio summary complete:", portfolio_summary)
        
        print("SUCCESS: Dashboard logic runs fine outside of Flask context.")
        
    except Exception as e:
        import traceback
        print("FAILED with exception:")
        traceback.print_exc()

if __name__ == '__main__':
    debug_dashboard()
