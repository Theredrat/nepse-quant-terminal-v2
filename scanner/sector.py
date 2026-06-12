"""
scanner/sector.py - Sector analysis and rotation
"""
from typing import List, Dict


SECTORS = [
    "Commercial Banks", "Development Banks", "Finance",
    "Microfinance", "Life Insurance", "Non Life Insurance",
    "Hydro Power", "Manufacturing", "Hotels And Tourism",
    "Tradings", "Investment", "Others"
]


def get_sector_performance(conn, days=20) -> List[Dict]:
    """Get sector performance ranking."""
    rows = conn.execute("""
        SELECT f.sector,
               COUNT(DISTINCT s.symbol) as stocks,
               AVG((s.close - s2.close) / s2.close * 100) as avg_return
        FROM stock_prices s
        JOIN fundamentals f ON s.symbol=f.symbol
        JOIN (
            SELECT symbol, close
            FROM stock_prices
            WHERE date >= date('now', '-' || ? || ' days')
            AND close>0
            ORDER BY date ASC
        ) s2 ON s.symbol=s2.symbol
        WHERE s.date=(SELECT MAX(date) FROM stock_prices WHERE close>0)
        AND s.close>0
        GROUP BY f.sector
        ORDER BY avg_return DESC
    """, (days,)).fetchall()

    result = []
    for r in rows:
        if r[0]:
            result.append({
                "sector":     r[0],
                "stocks":     r[1],
                "avg_return": round(r[2] or 0, 2),
            })
    return result


def get_sector_breadth(conn) -> List[Dict]:
    """Get % of stocks above 20d MA per sector."""
    rows = conn.execute("""
        SELECT f.sector,
               COUNT(*) as total,
               SUM(CASE WHEN s.close > a.avg20 THEN 1 ELSE 0 END) as above
        FROM stock_prices s
        JOIN fundamentals f ON s.symbol=f.symbol
        JOIN (
            SELECT symbol, AVG(close) as avg20
            FROM stock_prices
            WHERE date >= date('now','-20 days') AND close>0
            GROUP BY symbol
        ) a ON s.symbol=a.symbol
        WHERE s.date=(SELECT MAX(date) FROM stock_prices WHERE close>0)
        AND s.close>0
        GROUP BY f.sector
        ORDER BY f.sector
    """).fetchall()

    result = []
    for r in rows:
        if r[0] and r[1]:
            pct = round(r[2] / r[1] * 100, 1)
            result.append({
                "sector":  r[0],
                "total":   r[1],
                "above":   r[2],
                "breadth": pct,
            })
    return result


def get_sector_of_symbol(conn, symbol: str) -> str:
    """Get sector for a symbol."""
    r = conn.execute(
        "SELECT sector FROM fundamentals WHERE symbol=?",
        (symbol,)
    ).fetchone()
    return r[0] if r else "Unknown"


def get_top_sectors(conn, days=20, top_n=3) -> List[str]:
    """Get top performing sectors."""
    perf = get_sector_performance(conn, days=days)
    return [s["sector"] for s in perf[:top_n]]
