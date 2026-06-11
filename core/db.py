"""
core/db.py - Database connection and core queries
"""
import sqlite3
import os
from pathlib import Path

# DB path
BASE_DIR = Path(__file__).parent.parent
DB_PATH = BASE_DIR / "data" / "nepse_market_data.db"


def get_connection(db_path=None):
    """Get SQLite connection."""
    path = db_path or DB_PATH
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def get_latest_date(conn):
    """Get latest trading date in DB."""
    r = conn.execute(
        "SELECT MAX(date) FROM stock_prices WHERE close>0"
    ).fetchone()
    return r[0] if r else None


def get_all_symbols(conn):
    """Get all equity symbols."""
    rows = conn.execute(
        "SELECT DISTINCT symbol FROM stock_prices "
        "WHERE symbol != 'NEPSE' ORDER BY symbol"
    ).fetchall()
    return [r[0] for r in rows]


def get_price_history(conn, symbol, days=252):
    """Get price history for a symbol."""
    rows = conn.execute("""
        SELECT date, open, high, low, close, volume
        FROM stock_prices
        WHERE symbol=? AND close>0
        ORDER BY date DESC
        LIMIT ?
    """, (symbol, days)).fetchall()
    return list(reversed(rows))


def get_nepse_index(conn, days=252):
    """Get NEPSE index history."""
    rows = conn.execute("""
        SELECT date, close, volume
        FROM stock_prices
        WHERE symbol='NEPSE' AND close>0
        AND volume>100000000
        ORDER BY date DESC
        LIMIT ?
    """, (days,)).fetchall()
    return list(reversed(rows))
