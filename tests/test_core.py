"""
tests/test_core.py - Core layer tests
"""
import pytest
import sqlite3
import tempfile
import os
from core.utils import today, days_ago, pct_change, format_number, is_trading_day
from core.db import get_connection, get_latest_date, get_all_symbols


def test_today_format():
    t = today()
    assert len(t) == 10
    assert t[4] == "-"
    assert t[7] == "-"


def test_days_ago():
    d = days_ago(7)
    assert len(d) == 10
    assert d < today()


def test_pct_change():
    assert pct_change(100, 110) == 10.0
    assert pct_change(100, 90)  == -10.0
    assert pct_change(0, 100)   == 0.0


def test_format_number():
    assert format_number(1_500_000)     == "1.5M"
    assert format_number(2_000_000_000) == "2.0B"
    assert format_number(5_000)         == "5.0K"


def test_db_connection():
    """Test DB connection with temp DB."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        tmp = f.name
    try:
        conn = sqlite3.connect(tmp)
        conn.execute("""CREATE TABLE stock_prices (
            symbol TEXT, date TEXT, open REAL,
            high REAL, low REAL, close REAL, volume REAL,
            UNIQUE(symbol, date)
        )""")
        conn.execute(
            "INSERT INTO stock_prices VALUES (?,?,?,?,?,?,?)",
            ("NABIL", "2026-06-10", 1200, 1250, 1190, 1230, 5000000)
        )
        conn.commit()

        r = conn.execute(
            "SELECT close FROM stock_prices WHERE symbol='NABIL'"
        ).fetchone()
        assert r[0] == 1230
        conn.close()
    finally:
        os.unlink(tmp)


def test_get_latest_date():
    """Test get_latest_date with temp DB."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        tmp = f.name
    try:
        conn = sqlite3.connect(tmp)
        conn.execute("""CREATE TABLE stock_prices (
            symbol TEXT, date TEXT, close REAL
        )""")
        conn.execute("INSERT INTO stock_prices VALUES ('NABIL','2026-06-10',1230)")
        conn.execute("INSERT INTO stock_prices VALUES ('NABIL','2026-06-09',1200)")
        conn.commit()

        latest = get_latest_date(conn)
        assert latest == "2026-06-10"
        conn.close()
    finally:
        os.unlink(tmp)
