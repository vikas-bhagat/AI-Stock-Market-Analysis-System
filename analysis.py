import pandas as pd
import numpy as np
from datetime import datetime

def calculate_indicators(df):
    """Calculates technical indicators on the given DataFrame."""
    if df is None or df.empty:
        return None
    
    # Work on a copy to avoid SettingWithCopyWarning
    df = df.copy()

    # 1. Moving Averages
    df['MA20'] = df['Close'].rolling(window=20).mean()
    df['MA50'] = df['Close'].rolling(window=50).mean()
    df['MA200'] = df['Close'].rolling(window=200).mean()

    # 2. Daily Returns
    df['Daily_Return'] = df['Close'].pct_change() * 100

    # 3. Volatility (20-day rolling standard deviation of returns)
    df['Volatility'] = df['Daily_Return'].rolling(window=20).std()

    # 4. RSI (Relative Strength Index)
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))

    # 5. MACD (Moving Average Convergence Divergence)
    exp1 = df['Close'].ewm(span=12, adjust=False).mean()
    exp2 = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = exp1 - exp2
    df['Signal_Line'] = df['MACD'].ewm(span=9, adjust=False).mean()

    return df

def generate_signals(df):
    """
    Generates signals using a weighted score of MA Crossover, RSI, and MACD.
    """
    if df is None or len(df) < 50:
        return "HOLD"
    
    latest = df.iloc[-1]
    
    # Signal Weights
    score = 0
    
    # 1. MA Crossover
    if latest['MA20'] > latest['MA50']: score += 1
    if latest['MA20'] < latest['MA50']: score -= 1
    
    # 2. RSI Signals
    if latest['RSI'] < 30: score += 1 # Oversold
    elif latest['RSI'] > 70: score -= 1 # Overbought
    
    # 3. MACD Crossover
    if latest['MACD'] > latest['Signal_Line']: score += 1
    elif latest['MACD'] < latest['Signal_Line']: score -= 1
    
    if score >= 2: return "BUY"
    elif score <= -2: return "SELL"
    return "HOLD"

def get_performance_summary(df):
    """Returns a summary of stock performance."""
    if df is None or df.empty:
        return {}
    
    current_price = float(df['Close'].iloc[-1])
    start_price = float(df['Close'].iloc[0])
    high_52w = float(df['High'].rolling(252).max().iloc[-1]) if len(df) >= 252 else float(df['High'].max())
    low_52w = float(df['Low'].rolling(252).min().iloc[-1]) if len(df) >= 252 else float(df['Low'].min())
    
    absolute_growth = current_price - start_price
    percentage_growth = (absolute_growth / start_price) * 100

    return {
        "current_price": round(current_price, 2),
        "start_price": round(start_price, 2),
        "growth_pct": round(percentage_growth, 2),
        "high_52w": round(high_52w, 2),
        "low_52w": round(low_52w, 2),
        "rsi": round(float(df['RSI'].iloc[-1]), 2) if 'RSI' in df.columns else 0
    }

def generate_trade_report(df, symbol):
    """
    Generates a professional trading report with support/resistance, 
    risk profile, and strategic levels. 
    Leniency: Minimum 1 session required for basic intelligence.
    """
    if df is None or len(df) < 1:
        print(f"CRITICAL ERROR for {symbol}: No data available.")
        return None
    
    # Ensure dataframe is properly formatted
    try:
        cols = {c.lower(): c for c in df.columns}
        close_col = cols.get('close', 'Close')
        high_col = cols.get('high', 'High')
        low_col = cols.get('low', 'Low')
        
        latest_price = float(df[close_col].iloc[-1])
        prev_close = float(df[close_col].iloc[-2]) if len(df) > 1 else latest_price
        
        abs_change = latest_price - prev_close
        pct_change = (abs_change / prev_close) * 100 if prev_close != 0 else 0
        
        # Indicator Fallbacks for short data
        def get_val(df, col, default=0):
            if col in df.columns and not pd.isna(df[col].iloc[-1]):
                return float(df[col].iloc[-1])
            return default

        volatility = get_val(df, 'Volatility', 0)
        if pd.isna(volatility) or volatility == 0:
            # Simple fallback volatility if indicators failed
            volatility = (df[close_col].pct_change().std() * 100) if len(df) > 2 else 0
            if pd.isna(volatility): volatility = 0
        
        status = "Net Gain" if abs_change > 0 else "Net Depreciation"
        
        # Resistance/Support (last 20 sessions or all available)
        support = float(df[low_col].tail(20).min()) if len(df) > 0 else latest_price
        resistance = float(df[high_col].tail(20).max()) if len(df) > 0 else latest_price
        
        # Strategic Rating (1-100)
        trend_score = 50
        ma50_val = df['MA50'].iloc[-1] if ('MA50' in df.columns and not pd.isna(df['MA50'].iloc[-1])) else latest_price
        rsi_val = df['RSI'].iloc[-1] if ('RSI' in df.columns and not pd.isna(df['RSI'].iloc[-1])) else 50

        if latest_price > ma50_val: trend_score += 20
        if rsi_val < 40: trend_score += 15 
        if rsi_val > 70: trend_score -= 15 
        
        # Risk Profile
        if volatility > 2.5: risk_profile = "High Volatility Asset Class"
        elif volatility > 1.2: risk_profile = "Moderate - Systematic Growth"
        else: risk_profile = "Low - Defensive Institutional Core"

        # Special note if data is thin
        data_integrity = "HIGH" if len(df) > 50 else "MODERATE" if len(df) > 15 else "BASIC - Real-Time Snapshot Mode"

# Exchange detection
        exchange = "NSE" if symbol.endswith(".NS") else "BSE" if symbol.endswith(".BO") else "Global Exchange"

        # Knowledge base for business info
        knowledge_base = {
            "RELIANCE": {"model": "Diversified energy, petrochemicals, retail, and telecommunications conglomerate.", "positioning": "Highest market capitalization in India.", "strategy": "Core portfolio holding."},
            "INFY": {"model": "Global IT services and consulting leader.", "positioning": "Tier-1 global IT services provider.", "strategy": "Long-term accumulation."},
            "TCS": {"model": "Global IT services and consulting provider.", "positioning": "Market leader in Indian IT sector.", "strategy": "Long-term accumulation on dips."},
            "ZOMATO": {"model": "Platform-based food delivery and B2B supplies.", "positioning": "Dominant player in Indian food delivery.", "strategy": "Growth-oriented positioning."},
            "TATASTEEL": {"model": "Geographically diversified steel producer.", "positioning": "Leading cost-efficient steel producer.", "strategy": "Cyclical positioning."},
            "HDFCBANK": {"model": "Full-service private sector bank.", "positioning": "Market leader in private banking.", "strategy": "Core institutional holding."},
            "SBIN": {"model": "Largest public sector bank.", "positioning": "Critical national financial infrastructure.", "strategy": "Systematic evaluation."},
            "ITC": {"model": "Multi-business conglomerate.", "positioning": "Dominant in organized cigarette trade.", "strategy": "Value-based positioning."},
            "ADANI": {"model": "Integrated infrastructure conglomerate.", "positioning": "Strategic national infrastructure.", "strategy": "Active momentum monitoring."},
            "WIPRO": {"model": "Technology services firm.", "positioning": "Tier-1 IT firm.", "strategy": "Selective positioning."},
            "AAPL": {"model": "Consumer electronics and services leader.", "positioning": "Dominant global brand.", "strategy": "Core technology holding."},
            "GOOG": {"model": "Search, cloud, and AI leader.", "positioning": "Critical internet infrastructure.", "strategy": "Long-term defensive."},
            "MSFT": {"model": "Cloud, software, and AI giant.", "positioning": "Critical enterprise infrastructure.", "strategy": "Defensive growth."},
            "AMZN": {"model": "E-commerce and cloud (AWS).", "positioning": "Dominant retail and cloud services.", "strategy": "Balanced positioning."},
            "TSLA": {"model": "EV and clean energy pioneer.", "positioning": "Strategic automotive disruptor.", "strategy": "Growth-oriented."},
            "NVDA": {"model": "GPU and AI chip leader.", "positioning": "Dominant AI chip provider.", "strategy": "Core AI holding."},
            "META": {"model": "Social media and VR leader.", "positioning": "Massive user base.", "strategy": "Growth monitoring."},
            "NFLX": {"model": "Streaming entertainment.", "positioning": "Dominant streaming platform.", "strategy": "Content-driven."}
        }

        # Company name mapping
        company_names = {
            "RELIANCE": "Reliance Industries Limited",
            "INFY": "Infosys Limited",
            "INFOSYS": "Infosys Limited",
            "ZOMATO": "Zomato Limited",
            "TATASTEEL": "Tata Steel Limited",
            "HDFCBANK": "HDFC Bank Limited",
            "SBIN": "State Bank of India",
            "SBI": "State Bank of India",
            "ITC": "ITC Limited",
            "TCS": "Tata Consultancy Services Limited",
            "ADANI": "Adani Enterprises Limited",
            "ADANIENT": "Adani Enterprises Limited",
            "WIPRO": "Wipro Limited",
            "AAPL": "Apple Inc.",
            "GOOG": "Alphabet Inc.",
            "GOOGL": "Alphabet Inc.",
            "MSFT": "Microsoft Corporation",
            "AMZN": "Amazon.com Inc.",
            "TSLA": "Tesla Inc.",
            "NVDA": "NVIDIA Corporation",
            "META": "Meta Platforms Inc.",
            "NFLX": "Netflix Inc.",
            "PYPL": "PayPal Holdings Inc."
        }

        stock_key = symbol.split('.')[0].upper()
        # Handle prefixes like ADANIPOWER, ADANIENT, TATAMOTORS
        found_key = None
        for k in company_names:
            if k in stock_key:
                found_key = k
                break
        
        company_name = company_names.get(found_key, stock_key)
        
        kb_info = knowledge_base.get(found_key, {
            "model": "Diversified commercial operations within the respective sector with a focus on sustainable revenue growth.",
            "positioning": "Established market participant with significant correlation to broader sector indices and macroeconomic indicators.",
            "strategy": "Systematic evaluation of risk-reward ratios at established technical nodes."
        })

        # Dynamic Institutional Risk Factors (Data-Backed)
        risk_factors = [
            "Systemic market volatility and interest rate fluctuations impacting cost of capital.",
            "Sector-specific regulatory changes or policy shifts by domestic governing bodies."
        ]
        
        if volatility > 2.0:
            risk_factors.append("Elevated historical volatility indicates potential for sharp capital erosion during technical retracements.")
        if rsi_val > 70:
            risk_factors.append("Indicator momentum signals overbought conditions; increased risk of short-term mean reversion.")
        elif rsi_val < 30:
            risk_factors.append("Extended technical oversold conditions; potential for liquidity-driven intraday volatility.")
            
        if abs(pct_change) > 3.0:
            risk_factors.append("Significant recent price variance increases the probability of corrective technical cycles.")
        
        risk_factors.append("Operational risks and competitive landscape evolution within the respective industry node.")

        # Market Prediction Narrative (Institutional Tone)
        trend_strength = "Bullish" if trend_score > 65 else "Bearish" if trend_score < 35 else "Neutral"
        final_rating = "Strong Buy" if trend_score > 75 else "Buy" if trend_score > 60 else "Avoid" if trend_score < 30 else "Hold"
        
        prediction_text = f"Short-term directional bias is {trend_strength.upper()}. "
        if rsi_val < 35: prediction_text += "Quantitative data suggests technical oversold conditions; high probability of mean reversion. "
        elif rsi_val > 65: prediction_text += "Indicators signal potential momentum exhaustion near psychological resistance levels. "
        
        return {
            "symbol": symbol,
            "stock_name": symbol.split('.')[0],
            "company_name": company_name,
            "exchange": exchange,
            "date": df.index[-1].strftime('%Y-%m-%d'),
            "issued_date": datetime.now().strftime('%Y-%m-%d'),
            "price": round(latest_price, 2),
            "prev_close": round(prev_close, 2),
            "abs_change": round(abs_change, 2),
            "pct_change": round(pct_change, 2),
            "status": status,
            "support": round(support, 2),
            "resistance": round(resistance, 2),
            "target_1": round(latest_price * 1.05, 2),
            "target_2": round(latest_price * 1.12, 2),
            "stop_loss": round(support * 0.98, 2),
            "risk_profile": risk_profile,
            "risk_factors": risk_factors,
            "profitability_score": min(max(trend_score, 0), 100),
            "volatility": round(volatility, 2),
            "prediction": prediction_text,
            "trend_strength": trend_strength,
            "rating": final_rating,
            "data_integrity": data_integrity,
            "business_model": kb_info["model"],
            "industry_positioning": kb_info["positioning"],
            "institutional_strategy": kb_info["strategy"],
            "disclaimer": "This analysis is probability-based, not guaranteed, and provided for decision support only. All outcomes remain market-dependent."
        }
    except Exception as e:
        print(f"REPORT CALCULATION ERROR for {symbol}: {e}")
        return None

def predict_risk_reversal(df, symbol="Unknown", ai_forecast=None, pnl_pct=None):
    """
    Analyzes technical divergence, momentum shifts, and AI forecasts 
    to predict potential reversals.
    pnl_pct: Current unrealized P&L percentage from portfolio
    ai_forecast: Dict from train_and_predict results
    Returns: (bool is_risk, str reason)
    """
    # 0. --- Significant Unrealized Loss Alert (Phase 16 Requirement) ---
    # High Priority: Alert if the holding is significantly underwater
    if pnl_pct is not None and pnl_pct <= -3.0:
        return True, f"Significant Unrealized Loss: Holding is underwater by {pnl_pct}%. Immediate risk assessment required."

    if df is None or len(df) < 14:
        return False, None

    latest = df.iloc[-1]
    prev = df.iloc[-2]
    
    # 0.1 --- AI Strategic Forecast Risk (Phase 13 Requirement) ---
    if ai_forecast and 5 in ai_forecast:
        f5 = ai_forecast[5]['prediction']
        curr = latest['Close']
        if f5 < curr * 0.95: # > 5% decline predicted in 5 days
            return True, "AI predicts a significant decline soon. Consider selling to reduce potential loss."

    # --- Simulated News Sentiment (Phase 7 Requirement) ---
    # In a real app, this would use a News API + NLP model
    # Here we simulate based on recent volatility and price action
    sentiment_score = 1.0 # 1.0 is neutral
    if latest['Volatility'] > 2.5 and latest['Daily_Return'] < 0:
        sentiment_score = 0.4 # Negative sentiment on drop
    elif latest['Daily_Return'] > 2.0:
        sentiment_score = 1.2 # Euphoric sentiment
    
    # 1. Bearish RSI Divergence (Price up, RSI down)
    if latest['Close'] > prev['Close'] and latest['RSI'] < prev['RSI'] and latest['RSI'] > 60:
        return True, "This stock may decline soon. Consider selling to reduce potential loss."

    # 2. Sentiment-Technical Convergence Risk
    if sentiment_score < 0.5 and latest['RSI'] > 50:
        return True, "This stock may decline soon. Consider selling to reduce potential loss."

    # 3. Overbought Reversal (RSI > 75 and MACD crossing below signal)
    if latest['RSI'] > 75 and latest['MACD'] < latest['Signal_Line'] and prev['MACD'] >= prev['Signal_Line']:
        return True, "This stock may decline soon. Consider selling to reduce potential loss."

    # 4. Volatility Compression Reversal
    if latest['Volatility'] > 2.0 and latest['Close'] > latest['MA20'] * 1.03:
        return True, "This stock may decline soon. Consider selling to reduce potential loss."

    # 5. Bearish Momentum Shift
    if latest['Daily_Return'] < -1.5 and latest['Volatility'] > prev['Volatility']:
        return True, "This stock may decline soon. Consider selling to reduce potential loss."

    return False, None
