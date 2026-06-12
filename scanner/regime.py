"""
scanner/regime.py - Market Regime Analyzer (Option 43)
"""
from typing import Dict
from core.config import MIN_VOLUME


def get_market_regime(conn) -> Dict:
    """Compute current market regime score (0-8)."""

    # S1: Breadth - % stocks above 20d MA
    r = conn.execute("""
        SELECT COUNT(DISTINCT s.symbol) as total,
               SUM(CASE WHEN s.close > a.avg20 THEN 1 ELSE 0 END) as above
        FROM stock_prices s
        JOIN (
            SELECT symbol, AVG(close) as avg20
            FROM stock_prices
            WHERE date >= date('now','-20 days') AND close>0
            GROUP BY symbol
        ) a ON s.symbol=a.symbol
        WHERE s.date=(SELECT MAX(date) FROM stock_prices WHERE close>0)
        AND s.close>0 AND s.symbol!='NEPSE'
    """).fetchone()
    breadth = (r[1]/r[0]*100) if (r and r[0]) else 50.0

    # S2: Volume ratio (20d vs 120d)
    snap = conn.execute(
        "SELECT MAX(date) FROM stock_prices WHERE close>0"
    ).fetchone()[0]
    d20  = conn.execute(
        "SELECT date FROM stock_prices WHERE symbol='NEPSE' "
        "AND close>0 ORDER BY date DESC LIMIT 1 OFFSET 19"
    ).fetchone()
    d120 = conn.execute(
        "SELECT date FROM stock_prices WHERE symbol='NEPSE' "
        "AND close>0 ORDER BY date DESC LIMIT 1 OFFSET 119"
    ).fetchone()

    v20 = v120 = 1.0
    if d20 and d120:
        v20  = conn.execute(
            "SELECT AVG(volume) FROM stock_prices "
            "WHERE symbol='NEPSE' AND date>=? AND date<=? "
            "AND volume>?", (d20[0], snap, MIN_VOLUME)
        ).fetchone()[0] or 1.0
        v120 = conn.execute(
            "SELECT AVG(volume) FROM stock_prices "
            "WHERE symbol='NEPSE' AND date>=? AND date<=? "
            "AND volume>?", (d120[0], snap, MIN_VOLUME)
        ).fetchone()[0] or 1.0
    vol_ratio = round(v20 / v120, 2)

    # S3: Trend slope (60d price change %)
    rows = conn.execute("""
        SELECT close FROM stock_prices
        WHERE symbol='NEPSE' AND close>0
        ORDER BY date DESC LIMIT 60
    """).fetchall()
    if len(rows) >= 2:
        slope = (rows[0][0] - rows[-1][0]) / rows[-1][0] * 100
    else:
        slope = 0.0

    # S4: MA200 ratio
    avg_now = conn.execute(
        "SELECT AVG(close) FROM stock_prices "
        "WHERE symbol!='NEPSE' AND close>0 "
        "AND date=(SELECT MAX(date) FROM stock_prices WHERE close>0)"
    ).fetchone()[0] or 1.0
    avg200 = conn.execute(
        "SELECT AVG(close) FROM stock_prices "
        "WHERE symbol!='NEPSE' AND close>0 "
        "AND date >= date('now','-200 days')"
    ).fetchone()[0] or 1.0
    ma200_ratio = round(avg_now / avg200, 3)

    # S5: 52W position
    hi52 = conn.execute(
        "SELECT MAX(close) FROM stock_prices "
        "WHERE symbol='NEPSE' AND close>0 "
        "AND date >= date('now','-365 days')"
    ).fetchone()[0] or 1.0
    lo52 = conn.execute(
        "SELECT MIN(close) FROM stock_prices "
        "WHERE symbol='NEPSE' AND close>0 "
        "AND date >= date('now','-365 days')"
    ).fetchone()[0] or 0.0
    curr = rows[0][0] if rows else 0.0
    pos52 = (curr - lo52) / (hi52 - lo52) * 100 if hi52 > lo52 else 50.0

    # Scoring
    s1 = 2 if breadth   >= 60  else (1 if breadth   >= 40  else 0)
    s2 = 2 if vol_ratio >= 1.2 else (1 if vol_ratio >= 0.8 else 0)
    s3 = 2 if slope     >= 3   else (1 if slope     >= 0   else 0)
    s4 = 2 if ma200_ratio >= 1.05 else (1 if ma200_ratio >= 0.97 else 0)
    score = s1 + s2 + s3 + s4

    if score >= 7:
        label = "UPTREND"
    elif score >= 5:
        label = "SIDEWAYS"
    elif score >= 3:
        label = "WEAK"
    else:
        label = "DOWNTREND"

    return {
        "score":      score,
        "label":      label,
        "breadth":    round(breadth, 1),
        "vol_ratio":  vol_ratio,
        "slope":      round(slope, 2),
        "ma200_ratio": ma200_ratio,
        "pos52":      round(pos52, 1),
    }
