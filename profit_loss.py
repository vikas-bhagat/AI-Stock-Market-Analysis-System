# -*- coding: utf-8 -*-
def calculate_unrealized_pnl(holdings, current_prices):
    """
    Calculates Unrealized P&L for all active holdings.
    holdings: List of dicts with ['symbol', 'average_price', 'quantity']
    current_prices: Dict mapping symbol to current price
    """
    results = []
    total_investment = 0.0
    total_current_value = 0.0

    print(f"DEBUG: Processing {len(holdings)} holdings for P&L logic...")

    for h in holdings:
        try:
            symbol = h.get('symbol', 'UNKNOWN')
            buy_price = float(h.get('average_price', 0))
            qty = float(h.get('quantity', 0))
            
            # Identify if we have a "real" live price or a fallback
            live_price_val = current_prices.get(symbol)
            is_live = live_price_val is not None and live_price_val > 0
            
            # Fallback only as a last resort
            curr_price = float(live_price_val) if is_live else buy_price
            
            investment = buy_price * qty
            curr_value = curr_price * qty
            pnl = curr_value - investment
            
            # Institutional Precision: calculate percentage with high accuracy before rounding
            pnl_pct = 0.0
            if investment > 0:
                pnl_pct = ((curr_price - buy_price) / buy_price) * 100
            
            total_investment += investment
            total_current_value += curr_value
            
            # Enhanced debug logging to track P&L calculation
            print(f"DEBUG: {symbol} | Buy: Rs{buy_price:.2f} | Current: Rs{curr_price:.2f} | Qty: {qty} | P&L%: {pnl_pct:.2f}% | Live: {is_live}")
            
            results.append({
                "symbol": symbol,
                "quantity": qty,
                "buy_price": round(buy_price, 2),
                "current_price": round(curr_price, 2),
                "pnl": round(pnl, 2),
                "pnl_pct": round(pnl_pct, 2),
                "status": "PROFIT" if pnl >= 0 else "LOSS",
                "is_live": is_live
            })
        except Exception as e:
            print(f"DEBUG: Error calculating P&L for {h}: {e}")
            continue

    # Calculate Overall Portfolio Metrics with Institutional Precision
    overall_pnl = float(total_current_value) - float(total_investment)
    
    # Standardize P&L percentage: (Total Value - Total Investment) / Total Investment * 100
    if total_investment > 0:
        overall_pct = (overall_pnl / total_investment) * 100
    else:
        overall_pct = 0.0
    
    # Ensure all summary values are rounded for UI display only at the final step
    summary = {
        "total_investment": round(float(total_investment), 2),
        "total_value": round(float(total_current_value), 2),
        "total_pnl": round(float(overall_pnl), 2),
        "total_pnl_pct": round(float(overall_pct), 2)
    }
    
    print(f"DEBUG: P&L Summary - Investment: Rs{summary['total_investment']}, Value: Rs{summary['total_value']}, P&L: Rs{summary['total_pnl']} ({summary['total_pnl_pct']}%)")
    
    return {
        "holdings": results,
        "summary": summary
    }

def calculate_realized_pnl(transactions):
    """
    Calculates Realized P&L from sold transactions.
    Simplification: Deducts sell revenue from initial buy cost.
    Requires FIFO or similar logic for full accuracy, but here we summarize.
    """
    realized_total = 0
    # Logic: For each 'SELL', find the corresponding 'BUY' average (this usually comes from DB)
    # Since we are in a module, we assume 'transactions' are already enriched or matched.
    for t in transactions:
        if t['type'] == 'SELL':
            # Profit = (Sell Price - Buy Price) * Quantity
            # Note: buy_price must be passed in the transaction data for this simplified view
            realized_total += (t['price'] - t['buy_price_at_time']) * t['quantity']
            
    return round(realized_total, 2)

# Re-including SIP/Lumpsum for completeness in the same module
def calculate_sip(monthly_investment, annual_return_rate, years):
    monthly_rate = annual_return_rate / (12 * 100)
    months = years * 12
    future_value = monthly_investment * ((((1 + monthly_rate)**months) - 1) / monthly_rate) * (1 + monthly_rate)
    return round(future_value, 2)
