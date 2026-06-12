"""
paper/portfolio.py - Paper trading portfolio tracker
"""
import sqlite3
import datetime
from typing import List, Dict, Optional
from core.config import DB_PATH
from core.utils import today, nepal_now


PAPER_DB = str(DB_PATH).replace("nepse_market_data.db", "paper_portfolio.db")


def init_paper_db(db_path=None):
    """Initialize paper trading tables."""
    path = db_path or PAPER_DB
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS paper_trades (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol      TEXT NOT NULL,
            action      TEXT NOT NULL,
            quantity    REAL NOT NULL,
            price       REAL NOT NULL,
            amount      REAL NOT NULL,
            date        TEXT NOT NULL,
            reason      TEXT,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS paper_portfolio (
            symbol      TEXT PRIMARY KEY,
            quantity    REAL NOT NULL,
            avg_price   REAL NOT NULL,
            invested    REAL NOT NULL,
            first_buy   TEXT,
            last_update TEXT
        );

        CREATE TABLE IF NOT EXISTS paper_cash (
            id      INTEGER PRIMARY KEY CHECK (id=1),
            balance REAL NOT NULL DEFAULT 1000000
        );

        INSERT OR IGNORE INTO paper_cash (id, balance) VALUES (1, 1000000);
    """)
    conn.commit()
    conn.close()


def get_cash(db_path=None) -> float:
    """Get current cash balance."""
    path = db_path or PAPER_DB
    conn = sqlite3.connect(path)
    r = conn.execute("SELECT balance FROM paper_cash WHERE id=1").fetchone()
    conn.close()
    return r[0] if r else 0.0


def buy(symbol: str, quantity: float, price: float,
        reason: str = "", db_path=None) -> Dict:
    """Execute paper buy order."""
    path = db_path or PAPER_DB
    conn = sqlite3.connect(path)
    amount = quantity * price
    cash = conn.execute("SELECT balance FROM paper_cash WHERE id=1").fetchone()[0]

    if cash < amount:
        conn.close()
        return {"status": "error", "msg": f"Insufficient cash. Have {cash:.0f}, need {amount:.0f}"}

    # Deduct cash
    conn.execute("UPDATE paper_cash SET balance=balance-? WHERE id=1", (amount,))

    # Record trade
    conn.execute("""
        INSERT INTO paper_trades (symbol,action,quantity,price,amount,date,reason)
        VALUES (?,?,?,?,?,?,?)
    """, (symbol, "BUY", quantity, price, amount, today(), reason))

    # Update portfolio
    existing = conn.execute(
        "SELECT quantity, avg_price, invested FROM paper_portfolio WHERE symbol=?",
        (symbol,)
    ).fetchone()

    if existing:
        new_qty   = existing[0] + quantity
        new_inv   = existing[2] + amount
        new_avg   = new_inv / new_qty
        conn.execute("""
            UPDATE paper_portfolio
            SET quantity=?, avg_price=?, invested=?, last_update=?
            WHERE symbol=?
        """, (new_qty, new_avg, new_inv, today(), symbol))
    else:
        conn.execute("""
            INSERT INTO paper_portfolio (symbol,quantity,avg_price,invested,first_buy,last_update)
            VALUES (?,?,?,?,?,?)
        """, (symbol, quantity, price, amount, today(), today()))

    conn.commit()
    conn.close()
    return {"status": "ok", "symbol": symbol, "qty": quantity,
            "price": price, "amount": amount}


def sell(symbol: str, quantity: float, price: float,
         reason: str = "", db_path=None) -> Dict:
    """Execute paper sell order."""
    path = db_path or PAPER_DB
    conn = sqlite3.connect(path)

    existing = conn.execute(
        "SELECT quantity, avg_price, invested FROM paper_portfolio WHERE symbol=?",
        (symbol,)
    ).fetchone()

    if not existing or existing[0] < quantity:
        conn.close()
        held = existing[0] if existing else 0
        return {"status": "error", "msg": f"Not enough shares. Have {held}, selling {quantity}"}

    amount  = quantity * price
    pnl     = (price - existing[1]) * quantity

    # Add cash
    conn.execute("UPDATE paper_cash SET balance=balance+? WHERE id=1", (amount,))

    # Record trade
    conn.execute("""
        INSERT INTO paper_trades (symbol,action,quantity,price,amount,date,reason)
        VALUES (?,?,?,?,?,?,?)
    """, (symbol, "SELL", quantity, price, amount, today(), reason))

    # Update portfolio
    new_qty = existing[0] - quantity
    if new_qty <= 0:
        conn.execute("DELETE FROM paper_portfolio WHERE symbol=?", (symbol,))
    else:
        new_inv = existing[2] - (existing[1] * quantity)
        conn.execute("""
            UPDATE paper_portfolio
            SET quantity=?, invested=?, last_update=?
            WHERE symbol=?
        """, (new_qty, new_inv, today(), symbol))

    conn.commit()
    conn.close()
    return {"status": "ok", "symbol": symbol, "qty": quantity,
            "price": price, "amount": amount, "pnl": pnl}


def get_portfolio(db_path=None) -> List[Dict]:
    """Get current portfolio positions."""
    path = db_path or PAPER_DB
    conn = sqlite3.connect(path)
    rows = conn.execute("""
        SELECT symbol, quantity, avg_price, invested, first_buy
        FROM paper_portfolio
        ORDER BY invested DESC
    """).fetchall()
    conn.close()

    positions = []
    for r in rows:
        positions.append({
            "symbol":    r[0],
            "quantity":  r[1],
            "avg_price": r[2],
            "invested":  r[3],
            "first_buy": r[4],
        })
    return positions


def get_pnl(market_db=None, paper_db=None) -> Dict:
    """Calculate current P&L using latest market prices."""
    from core.db import get_connection
    positions = get_portfolio(paper_db)
    cash = get_cash(paper_db)

    mconn = get_connection(market_db)
    total_invested = 0
    total_current  = 0
    rows = []

    for pos in positions:
        r = mconn.execute("""
            SELECT close FROM stock_prices
            WHERE symbol=? AND close>0
            ORDER BY date DESC LIMIT 1
        """, (pos["symbol"],)).fetchone()

        current_price = r[0] if r else pos["avg_price"]
        current_val   = pos["quantity"] * current_price
        pnl           = current_val - pos["invested"]
        pnl_pct       = pnl / pos["invested"] * 100 if pos["invested"] else 0

        total_invested += pos["invested"]
        total_current  += current_val

        rows.append({
            **pos,
            "current_price": current_price,
            "current_val":   current_val,
            "pnl":           pnl,
            "pnl_pct":       round(pnl_pct, 2),
        })

    mconn.close()
    total_pnl = total_current - total_invested

    return {
        "positions":       rows,
        "cash":            cash,
        "total_invested":  total_invested,
        "total_current":   total_current,
        "total_pnl":       total_pnl,
        "total_pnl_pct":   round(total_pnl / total_invested * 100, 2) if total_invested else 0,
        "portfolio_value": total_current + cash,
    }
