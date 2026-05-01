import time
import random
import numpy as np
import pandas as pd
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required
from sklearn.linear_model import LinearRegression
from data_fetch import fetch_stock_data, resolve_symbol

ai_brain_bp = Blueprint('ai_brain', __name__)

_stock_cache = {}

def analyze_stock_ai(symbol, investment_amount=0, scenario="Normal Market Conditions"):
    """
    REAL AI + ML Analysis using Yahoo Finance API
    - Linear Regression for prediction
    - Trend Analysis (Moving Average)
    - Volatility Risk Assessment
    - Scenario-based adjustments
    - AI Decision Engine with probability scoring
    """
    resolved_symbol, _ = resolve_symbol(symbol)
    if resolved_symbol is None:
        return {"error": "Invalid stock symbol"}
    
    df = fetch_stock_data(resolved_symbol, period='3mo', interval='1d')
    
    if df is None or len(df) < 30:
        return {"error": "Unable to fetch stock data (need at least 30 days)"}
    
    closes = df['Close'].values
    current_price = float(closes[-1])
    
    # === 1. MACHINE LEARNING: Linear Regression ===
    X = np.arange(len(closes)).reshape(-1, 1)
    y = closes
    
    model = LinearRegression()
    model.fit(X, y)
    predicted_price_lr = model.predict(np.array([[len(closes) + 5]]))[0]  # Predict 5 days ahead
    
    # === Apply Scenario Adjustment ===
    scenario_multipliers = {
        "Normal Market Conditions": 1.0,
        "Tech & AI Boom": 1.05,
        "Economic Recession": 0.95,
        "Severe Market Crash": 0.90,
        "Global War Impact": 0.92
    }
    
    multiplier = scenario_multipliers.get(scenario, 1.0)
    predicted_price = predicted_price_lr * multiplier
    
    # Calculate return - don't clip early
    expected_return = ((predicted_price - current_price) / current_price) * 100
    
    # Don't clip - show real difference for scenarios
    
    # === 2. TREND ANALYSIS (Moving Average) ===
    short_ma = np.mean(closes[-5:])
    long_ma = np.mean(closes[-20:]) if len(closes) >= 20 else np.mean(closes[-10:])
    
    if short_ma > long_ma:
        trend = "Uptrend"
    else:
        trend = "Downtrend"
    
    # === 3. VOLATILITY (Risk) ===
    returns = np.diff(closes) / closes[:-1] * 100
    volatility = float(np.std(returns))
    
    if volatility < 1.5:
        volatility_level = "Low"
    elif volatility <= 3.0:
        volatility_level = "Medium"
    else:
        volatility_level = "High"
    
    # === 4. SENTIMENT (Simple AI) ===
    if expected_return > 2:
        sentiment = "Positive"
    elif expected_return < -2:
        sentiment = "Negative"
    else:
        sentiment = "Neutral"
    
    # === 5. BUY/SELL PROBABILITY Calculation ===
    if expected_return > 0:
        buy_probability = min(90, int(50 + expected_return * 5))
        sell_probability = 100 - buy_probability
    else:
        sell_probability = min(90, int(50 + abs(expected_return) * 5))
        buy_probability = 100 - sell_probability
    
    # === 6. AI DECISION ENGINE (Probability Based) ===
    buy_score = 0
    
    # Base score
    buy_score += 30
    
    # Expected return scoring
    if expected_return > 0:
        buy_score += 30
    if expected_return > 3:
        buy_score += 10
    if expected_return > 5:
        buy_score += 10
    if expected_return < -3:
        buy_score -= 15
    
    # Trend scoring
    if trend == "Uptrend":
        buy_score += 20
    else:
        buy_score += 5
    
    # Volatility scoring
    if volatility_level == "Low":
        buy_score += 15
    elif volatility_level == "Medium":
        buy_score += 5
    else:
        buy_score -= 10
    
    # Sentiment scoring
    if sentiment == "Positive":
        buy_score += 15
    elif sentiment == "Negative":
        buy_score -= 10
    
    # === 7. NORMALIZATION ===
    buy_score = max(0, min(95, buy_score))
    ai_confidence = int(buy_score)
    
    # === 7. SIGNAL GENERATION (Never Avoid) ===
    if buy_probability >= 70:
        signal = "Strong Buy"
    elif buy_probability >= 50:
        signal = "Moderate Buy"
    elif buy_probability >= 35:
        signal = "Hold"
    else:
        signal = "Hold"  # Never avoid - always return analysis
    
    # === 8. Expected Profit/Loss ===
    if investment_amount > 0:
        qty = investment_amount / current_price
        expected_profit_loss = (predicted_price_lr - current_price) * qty
    else:
        expected_profit_loss = expected_return  # Use % as default
    
    # === 9. Build Final Response ===
    result = {
        "current_price": round(current_price, 2),
        "predicted_price": round(predicted_price_lr, 2),
        "expected_return_percent": round(expected_return, 2),
        "expected_profit_loss": round(expected_profit_loss, 2),
        "signal": signal,
        "trend": trend,
        "risk": volatility_level,
        "sentiment": sentiment,
        "buy_probability": buy_probability,
        "sell_probability": sell_probability,
        "reason": f"AI analyzed {len(closes)} days under {scenario}. ML predicts {expected_return:.1f}% return."
    }
    
    return result


# Route to serve HTML page
@ai_brain_bp.route('/ai-brain', methods=['GET'])
def ai_brain_ui():
    return render_template('ai_brain.html')


# API endpoint for analysis
@ai_brain_bp.route('/ai-brain/analyze', methods=['POST'])
def ai_analyze():
    try:
        data = request.json
        amount = float(data.get('amount', 0))
        stock_symbol_input = data.get('stock_symbol', '').strip().upper()
        scenario = data.get('scenario', 'Normal Market Conditions')
        
        if not stock_symbol_input:
            return jsonify({
                "success": False,
                "error": "Please enter a stock symbol"
            }), 400
        
        result = analyze_stock_ai(stock_symbol_input, amount, scenario)
        
        if "error" in result:
            return jsonify({
                "success": False,
                "error": result["error"]
            }), 400
        
        # Calculate ai_confidence based on return
        ai_confidence = min(95, max(55, int(60 + abs(result["expected_return_percent"]) * 4)))
        
        # Return proper JSON
        response = {
            "success": True,
            "data": {
                "symbol": stock_symbol_input.replace('.NS', '').replace('.BO', ''),
                "currentPrice": result["current_price"],
                "predictedPrice": result["predicted_price"],
                "expectedReturn": result["expected_return_percent"],
                "expectedProfitLoss": result["expected_profit_loss"],
                "signal": result["signal"],
                "trend": result["trend"],
                "risk": result["risk"],
                "sentiment": result["sentiment"],
                "buy_probability": result["buy_probability"],
                "sell_probability": result["sell_probability"],
                "ai_confidence": ai_confidence,
                "scenario": result.get("scenario", "Normal Market Conditions"),
                "reason": result["reason"]
            }
        }
        
        return jsonify(response)
        
    except Exception as e:
        print(f"AI Brain Error: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500