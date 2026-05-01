import pandas as pd
import numpy as np

def calculate_cagr(start_value, end_value, years):
    """Calculates Compounded Annual Growth Rate (CAGR)."""
    if years == 0: return 0
    return ((end_value / start_value)**(1 / years) - 1) * 100

def analyze_mf_performance(df):
    """
    Analyzes Mutual Fund historical NAV data.
    Input: DataFrame with columns ['Date', 'NAV']
    """
    if df is None or df.empty:
        return {}

    current_nav = float(df['Close'].iloc[-1])
    one_year_ago_nav = float(df['Close'].iloc[-252]) if len(df) >= 252 else float(df['Close'].iloc[0])
    
    # 1 Year Return
    return_1y = ((current_nav - one_year_ago_nav) / one_year_ago_nav) * 100
    
    # Growth Consistency (Rolling 20-day returns SD)
    df['Daily_Return'] = df['Close'].pct_change()
    consistency_score = 100 - (df['Daily_Return'].std() * 1000) # Simple heuristic

    return {
        "current_nav": round(current_nav, 2),
        "return_1y": round(return_1y, 2),
        "consistency_score": round(max(0, consistency_score), 2), # 0-100 scale
        "risk_profile": "Low" if df['Daily_Return'].std() < 0.01 else "Moderate" if df['Daily_Return'].std() < 0.02 else "High"
    }

def compare_sip_vs_lumpsum(amount, annual_return, years):
    """Compares wealth created via SIP vs Lumpsum for the same total capital."""
    # Monthly SIP for the same total amount
    monthly_sip = amount / (years * 12)
    
    from profit_loss import calculate_sip, calculate_lumpsum
    
    sip_result = calculate_sip(monthly_sip, annual_return, years)
    lumpsum_result = calculate_lumpsum(amount, annual_return, years)
    
def predict_future_nav(current_nav, historical_cagr, years_list=[5, 10, 30]):
    """Projects future NAV for dedicated horizons."""
    projections = {}
    for years in years_list:
        future_val = current_nav * (1 + (historical_cagr / 100))**years
        projections[years] = round(future_val, 2)
    return projections
