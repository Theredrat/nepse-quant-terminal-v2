"""
scanner/signals.py - Core buy/sell signals (Option 4 + 5)
"""
from typing import List
from core.db import get_connection
from core.utils import today
from scanner.base import (
    Signal, get_active_symbols, get_price_series,
    get_latest_price, calc_sma, calc_rsi, calc_atr,
    passes_volume_filter
)


def calc_rs(conn, symbol: str, days=60) -> float:
    """Relative Strength vs NEPSE index."""
    rows = conn.execute("""
        SELECT s.close, n.close
        FROM stock_prices s
        JOIN stock_prices n ON s.date=n.date
        WHERE s.symbol=? AND n.symbol='NEPSE'
        AND s.close>0 AND n.close>0
        ORDER BY s.date DESC LIMIT ?
    """, (symbol, days)).fetchall()
    if len(rows) < 10:
        return 0.0
    stock_ret  = (rows[0][0] - rows[-1][0]) / rows[-1][0] * 100
    nepse_ret  = (rows[0][1] - rows[-1][1]) / rows[-1][1] * 100
    return round(stock_ret - nepse_ret, 2)


def quick_pick(conn, top_n=20) -> List[Signal]:
    """Option 4 - Quick Pick: price + volume signals."""
    signals = []
    symbols = get_active_symbols(conn)

    for sym in symbols:
        try:
            prices = get_price_series(conn, sym, days=60)
            if len(prices) < 20:
                continue

            closes  = [p["close"]  for p in prices]
            volumes = [p["volume"] for p in prices]
            highs   = [p["high"]   for p in prices]
            lows    = [p["low"]    for p in prices]

            latest = prices[-1]
            if not passes_volume_filter(latest):
                continue

            sma20 = calc_sma(closes, 20)
            sma50 = calc_sma(closes, 50)
            rsi   = calc_rsi(closes)
            atr   = calc_atr(highs, lows, closes)

            if not all([sma20, rsi, atr]):
                continue

            score  = 0.0
            reason = []

            # Price above SMA20
            if latest["close"] > sma20:
                score += 2.0
                reason.append("above MA20")

            # Price above SMA50
            if sma50 and latest["close"] > sma50:
                score += 1.5
                reason.append("above MA50")

            # RSI not overbought
            if 40 <= rsi <= 65:
                score += 2.0
                reason.append(f"RSI {rsi:.0f}")
            elif rsi < 40:
                score += 1.0
                reason.append(f"RSI oversold {rsi:.0f}")

            # Volume above average
            avg_vol = calc_sma(volumes, 20)
            if avg_vol and latest["volume"] > avg_vol * 1.2:
                score += 2.0
                reason.append("vol spike")

            # Near support (low of last 20 days)
            low20 = min(lows[-20:])
            if latest["close"] < low20 * 1.05:
                score += 2.5
                reason.append("near support")

            if score >= 5.0:
                signals.append(Signal(
                    symbol=sym,
                    signal_type="BUY",
                    score=round(score, 1),
                    reason=" | ".join(reason),
                    price=latest["close"],
                    volume=latest["volume"],
                ))
        except Exception:
            continue

    signals.sort(key=lambda x: x.score, reverse=True)
    return signals[:top_n]


def smart_pick(conn, top_n=15) -> List[Signal]:
    """Option 5 - Smart Pick: signals + RS + broker confirmation."""
    base_signals = quick_pick(conn, top_n=50)
    scored = []

    for sig in base_signals:
        try:
            # Add RS score
            rs = calc_rs(conn, sig.symbol)
            bonus = 0.0
            if rs > 10:
                bonus += 2.0
                sig.reason += f" | RS+{rs:.0f}"
            elif rs > 0:
                bonus += 1.0
                sig.reason += f" | RS+{rs:.0f}"
            elif rs < -10:
                bonus -= 1.0

            # Broker confirmation
            broker_row = conn.execute("""
                SELECT SUM(net_val) FROM broker_activity
                WHERE symbol=? AND date >= date('now','-5 days')
            """, (sig.symbol,)).fetchone()
            if broker_row and broker_row[0]:
                if broker_row[0] > 0:
                    bonus += 1.5
                    sig.reason += " | broker++"
                else:
                    bonus -= 0.5

            sig.score = round(sig.score + bonus, 1)
            scored.append(sig)
        except Exception:
            scored.append(sig)

    scored.sort(key=lambda x: x.score, reverse=True)
    return scored[:top_n]
