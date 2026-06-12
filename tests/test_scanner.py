"""
tests/test_scanner.py - Scanner layer tests
"""
import pytest
import sqlite3
import tempfile
import os
from scanner.base import Signal, calc_sma, calc_rsi, calc_atr, passes_volume_filter


def test_signal_creation():
    s = Signal(symbol="NABIL", signal_type="BUY", score=7.5, reason="Test")
    assert s.symbol == "NABIL"
    assert s.signal_type == "BUY"
    assert s.score == 7.5


def test_signal_str():
    s = Signal(symbol="NABIL", signal_type="BUY", score=7.5, reason="Test")
    assert "NABIL" in str(s)
    assert "BUY" in str(s)


def test_calc_sma():
    prices = [10, 20, 30, 40, 50]
    assert calc_sma(prices, 3) == 40.0
    assert calc_sma(prices, 5) == 30.0
    assert calc_sma(prices, 10) is None


def test_calc_rsi():
    # Trending up prices
    prices = [100 + i for i in range(20)]
    rsi = calc_rsi(prices)
    assert rsi is not None
    assert 0 <= rsi <= 100

    # Not enough data
    assert calc_rsi([100, 101], period=14) is None


def test_calc_atr():
    highs  = [110 + i for i in range(20)]
    lows   = [90  + i for i in range(20)]
    closes = [100 + i for i in range(20)]
    atr = calc_atr(highs, lows, closes)
    assert atr is not None
    assert atr > 0


def test_passes_volume_filter():
    high_vol = {"volume": 500_000_000}
    low_vol  = {"volume": 50_000_000}
    assert passes_volume_filter(high_vol) is True
    assert passes_volume_filter(low_vol)  is False


def make_test_db():
    """Create temp DB with test data."""
    f = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp = f.name
    f.close()
    conn = sqlite3.connect(tmp)
    conn.execute("""CREATE TABLE stock_prices (
        symbol TEXT, date TEXT, open REAL,
        high REAL, low REAL, close REAL, volume REAL,
        UNIQUE(symbol,date)
    )""")
    conn.execute("""CREATE TABLE fundamentals (
        symbol TEXT PRIMARY KEY, sector TEXT
    )""")
    # Insert 60 days of test data for NABIL
    import datetime
    base = datetime.date(2026, 1, 1)
    for i in range(60):
        d = (base + datetime.timedelta(days=i)).isoformat()
        price = 1200 + i * 2
        conn.execute(
            "INSERT OR REPLACE INTO stock_prices VALUES (?,?,?,?,?,?,?)",
            ("NABIL", d, price, price+20, price-20, price, 200_000_000)
        )
        conn.execute(
            "INSERT OR REPLACE INTO stock_prices VALUES (?,?,?,?,?,?,?)",
            ("NEPSE", d, 2700+i, 2720+i, 2680+i, 2700+i, 5_000_000_000)
        )
    conn.execute("INSERT OR REPLACE INTO fundamentals VALUES ('NABIL','Commercial Banks')")
    conn.commit()
    conn.close()
    return tmp


def test_regime_with_data():
    from scanner.regime import get_market_regime
    tmp = make_test_db()
    try:
        conn = sqlite3.connect(tmp)
        regime = get_market_regime(conn)
        conn.close()
        assert "score" in regime
        assert "label" in regime
        assert regime["label"] in ["UPTREND","SIDEWAYS","WEAK","DOWNTREND"]
    finally:
        os.unlink(tmp)
