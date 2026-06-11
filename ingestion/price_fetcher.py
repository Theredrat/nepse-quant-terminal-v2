"""
ingestion/price_fetcher.py - Fetch daily price data from NEPSE API
"""
import datetime
import sqlite3
from typing import Optional

from core.config import DB_PATH
from core.utils import today, nepal_now


def get_nepse_client():
    """Get NepseUnofficialApi client."""
    from nepse import Nepse
    n = Nepse()
    n.setTLSVerification(False)
    return n


def fetch_live_prices(n) -> list:
    """Fetch today's prices from NEPSE API."""
    try:
        import pandas as pd
        data = n.getLiveMarket()
        if data is None:
            return []
        df = data if isinstance(data, pd.DataFrame) else pd.DataFrame(data)
        if df.empty:
            return []

        col_map = {}
        for c in df.columns:
            cl = c.lower()
            if cl in ("symbol", "stocksymbol", "scrip"):
                col_map[c] = "symbol"
            elif cl in ("lasttradedprice", "ltp", "closeprice", "close"):
                col_map[c] = "close"
            elif cl in ("openprice", "open"):
                col_map[c] = "open"
            elif cl in ("highprice", "high"):
                col_map[c] = "high"
            elif cl in ("lowprice", "low"):
                col_map[c] = "low"
            elif cl in ("totaltradedquantity", "volume", "qty"):
                col_map[c] = "volume"
        df = df.rename(columns=col_map)

        if "symbol" not in df.columns or "close" not in df.columns:
            return []

        for col in ["close", "open", "high", "low", "volume"]:
            if col in df.columns:
                import pandas as pd
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

        df = df[df["close"] > 0]
        prices = []
        for _, row in df.iterrows():
            sym = str(row.get("symbol", "")).strip()
            if not sym:
                continue
            prices.append({
                "symbol": sym,
                "open":   float(row.get("open",   row["close"])),
                "high":   float(row.get("high",   row["close"])),
                "low":    float(row.get("low",    row["close"])),
                "close":  float(row["close"]),
                "volume": float(row.get("volume", 0)),
            })
        return prices
    except Exception as e:
        print(f"[price_fetcher] fetch error: {e}")
        return []


def save_prices(prices: list, date_str: str, db_path=None) -> int:
    """Save prices to DB. Returns rows saved."""
    if not prices:
        return 0
    path = db_path or DB_PATH
    conn = sqlite3.connect(str(path))
    rows = [(p["symbol"], date_str, p["open"], p["high"],
             p["low"], p["close"], p["volume"]) for p in prices]
    conn.executemany(
        "INSERT OR REPLACE INTO stock_prices "
        "(symbol,date,open,high,low,close,volume) VALUES (?,?,?,?,?,?,?)",
        rows
    )
    conn.commit()
    saved = len(rows)
    conn.close()
    return saved


def run(db_path=None) -> dict:
    """Main entry: fetch and save today prices."""
    date_str = today()
    print(f"[price_fetcher] Fetching prices for {date_str}...")
    n = get_nepse_client()
    prices = fetch_live_prices(n)
    if not prices:
        print("[price_fetcher] No prices fetched.")
        return {"date": date_str, "saved": 0, "status": "empty"}
    saved = save_prices(prices, date_str, db_path)
    print(f"[price_fetcher] Saved {saved} rows for {date_str}")
    return {"date": date_str, "saved": saved, "status": "ok"}


if __name__ == "__main__":
    run()
