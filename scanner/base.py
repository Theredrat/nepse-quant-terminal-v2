"""
scanner/base.py - Base signal structure and common filters
"""
import sqlite3
from dataclasses import dataclass, field
from typing import List, Optional
from core.config import MIN_VOLUME


@dataclass
class Signal:
    """Single trading signal."""
    symbol:    str
    signal_type: str        # BUY, SELL, WATCH
    score:     float        # 0-10
    reason:    str
    price:     float = 0.0
    volume:    float = 0.0
    sector:    str   = ""
    extra:     dict  = field(default_factory=dict)

    def __str__(self):
        return f"{self.symbol} [{self.signal_type}] score={self.score:.1f} | {self.reason}"


def get_active_symbols(conn, min_days=20) -> List[str]:
    """Get symbols with sufficient recent data."""
    rows = conn.execute("""
        SELECT symbol, COUNT(*) as days
        FROM stock_prices
        WHERE symbol != 'NEPSE'
        AND close > 0
        AND date >= date('now', '-60 days')
        GROUP BY symbol
        HAVING days >= ?
        ORDER BY symbol
    """, (min_days,)).fetchall()
    return [r[0] for r in rows]


def get_latest_price(conn, symbol: str) -> Optional[dict]:
    """Get latest price data for a symbol."""
    r = conn.execute("""
        SELECT date, open, high, low, close, volume
        FROM stock_prices
        WHERE symbol=? AND close>0
        ORDER BY date DESC LIMIT 1
    """, (symbol,)).fetchone()
    if not r:
        return None
    return {
        "date":   r[0],
        "open":   r[1],
        "high":   r[2],
        "low":    r[3],
        "close":  r[4],
        "volume": r[5],
    }


def get_price_series(conn, symbol: str, days=60) -> List[dict]:
    """Get price series for a symbol."""
    rows = conn.execute("""
        SELECT date, open, high, low, close, volume
        FROM stock_prices
        WHERE symbol=? AND close>0
        ORDER BY date DESC LIMIT ?
    """, (symbol, days)).fetchall()
    return [{"date": r[0], "open": r[1], "high": r[2],
             "low": r[3], "close": r[4], "volume": r[5]}
            for r in reversed(rows)]


def passes_volume_filter(price: dict, min_volume=MIN_VOLUME) -> bool:
    """Check if stock passes minimum volume filter."""
    return price.get("volume", 0) >= min_volume


def calc_sma(prices: List[float], period: int) -> Optional[float]:
    """Calculate Simple Moving Average."""
    if len(prices) < period:
        return None
    return sum(prices[-period:]) / period


def calc_rsi(prices: List[float], period=14) -> Optional[float]:
    """Calculate RSI."""
    if len(prices) < period + 1:
        return None
    gains, losses = [], []
    for i in range(1, len(prices)):
        diff = prices[i] - prices[i-1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return round(100 - (100 / (1 + rs)), 2)


def calc_atr(highs: List[float], lows: List[float],
             closes: List[float], period=14) -> Optional[float]:
    """Calculate Average True Range."""
    if len(highs) < period + 1:
        return None
    trs = []
    for i in range(1, len(highs)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i-1]),
            abs(lows[i] - closes[i-1])
        )
        trs.append(tr)
    return round(sum(trs[-period:]) / period, 2)
