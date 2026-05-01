import pandas as pd
import numpy as np

def calculate_sharpe_ratio(returns, risk_free_rate=0.05):
    """
    Calculates the Sharpe Ratio of a portfolio.
    returns: Serie of portfolio daily returns
    risk_free_rate: Annualized risk-free rate (default 5%)
    """
    if returns is None or len(returns) < 2:
        return 0
    
    # Convert annual risk-free rate to daily
    daily_rf = (1 + risk_free_rate)**(1/252) - 1
    
    excess_returns = returns - daily_rf
    if excess_returns.std() == 0:
        return 0
        
    return (excess_returns.mean() / excess_returns.std()) * np.sqrt(252)

def get_portfolio_allocation(df_portfolio):
    """
    Returns asset allocation for pie charts.
    df_portfolio: DataFrame with ['symbol', 'current_value', 'asset_type']
    """
    if df_portfolio.empty:
        return {}
        
    allocation = df_portfolio.groupby('asset_type')['current_value'].sum().to_dict()
    total_value = sum(allocation.values())
    
    # Calculate percentages
    for k in allocation:
        allocation[k] = round((allocation[k] / total_value) * 100, 2)
        
    return allocation

def get_risk_metrics(df_portfolio_returns):
    """Calculates overall portfolio risk metrics."""
    if df_portfolio_returns is None or df_portfolio_returns.empty:
        return {
            "volatility": 0,
            "max_drawdown": 0,
            "sharpe_ratio": 0
        }
    
    volat = df_portfolio_returns.std() * np.sqrt(252) * 100
    
    # Max Drawdown
    cumulative = (1 + df_portfolio_returns).cumprod()
    peak = cumulative.expanding(min_periods=1).max()
    drawdown = (cumulative / peak) - 1
    max_dd = drawdown.min() * 100
    
    sharpe = calculate_sharpe_ratio(df_portfolio_returns)
    
    return {
        "volatility": round(volat, 2),
        "max_drawdown": round(max_dd, 2),
        "sharpe_ratio": round(sharpe, 2)
    }
