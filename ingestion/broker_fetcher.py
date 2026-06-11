"""
ingestion/broker_fetcher.py - Fetch daily broker/floorsheet data
"""
import sqlite3
from core.config import DB_PATH
from core.utils import today


def get_nepse_client():
    from nepse import Nepse
    n = Nepse()
    n.setTLSVerification(False)
    return n


def fetch_floorsheet(n) -> list:
    """Fetch today floorsheet from NEPSE API."""
    try:
        import pandas as pd
        print("[broker_fetcher] Fetching floorsheet...")
        data = n.getFloorSheet(show_progress=False)
        if data is None:
            return []
        df = data if isinstance(data, pd.DataFrame) else pd.DataFrame(data)
        if df.empty:
            return []

        col_map = {}
        for c in df.columns:
            cl = c.lower()
            if cl in ("stocksymbol", "symbol", "scrip"):
                col_map[c] = "symbol"
            elif cl in ("buyermemberid", "buyerbrokerid", "buyerbroker"):
                col_map[c] = "buyer_broker"
            elif cl in ("sellermemberid", "sellerbrokerid", "sellerbroker"):
                col_map[c] = "seller_broker"
            elif cl in ("contractamount", "amount", "value"):
                col_map[c] = "amount"
            elif cl in ("contractquantity", "quantity", "qty"):
                col_map[c] = "quantity"
        df = df.rename(columns=col_map)

        required = ["symbol", "buyer_broker", "seller_broker", "amount"]
        if not all(c in df.columns for c in required):
            print(f"[broker_fetcher] Missing columns: {df.columns.tolist()}")
            return []

        records = []
        for _, row in df.iterrows():
            sym    = str(row.get("symbol", "")).strip()
            buyer  = str(row.get("buyer_broker", "")).strip()
            seller = str(row.get("seller_broker", "")).strip()
            amt    = float(row.get("amount", 0) or 0)
            qty    = float(row.get("quantity", 0) or 0)
            if sym:
                records.append({
                    "symbol": sym,
                    "buyer":  buyer,
                    "seller": seller,
                    "amount": amt,
                    "qty":    qty,
                })
        print(f"[broker_fetcher] {len(records)} floorsheet rows fetched")
        return records
    except Exception as e:
        print(f"[broker_fetcher] fetch error: {e}")
        return []


def save_broker_data(records: list, date_str: str, db_path=None) -> int:
    """Aggregate and save broker activity to DB."""
    if not records:
        return 0
    path = db_path or DB_PATH

    # Aggregate per symbol+broker
    broker_map = {}
    for r in records:
        sym = r["symbol"]
        amt = r["amount"]
        qty = r["qty"]
        buyer  = r["buyer"]
        seller = r["seller"]

        if sym not in broker_map:
            broker_map[sym] = {}

        if buyer:
            if buyer not in broker_map[sym]:
                broker_map[sym][buyer] = {"buy_qty": 0, "sell_qty": 0,
                                           "buy_val": 0, "sell_val": 0}
            broker_map[sym][buyer]["buy_qty"] += qty
            broker_map[sym][buyer]["buy_val"] += amt

        if seller:
            if seller not in broker_map[sym]:
                broker_map[sym][seller] = {"buy_qty": 0, "sell_qty": 0,
                                            "buy_val": 0, "sell_val": 0}
            broker_map[sym][seller]["sell_qty"] += qty
            broker_map[sym][seller]["sell_val"] += amt

    rows = []
    for sym, brokers in broker_map.items():
        for broker_id, vals in brokers.items():
            net_qty = vals["buy_qty"] - vals["sell_qty"]
            net_val = vals["buy_val"] - vals["sell_val"]
            rows.append((
                sym, date_str, broker_id, None,
                vals["buy_qty"], vals["sell_qty"], net_qty,
                vals["buy_val"], vals["sell_val"], net_val
            ))

    conn = sqlite3.connect(str(path))
    conn.executemany("""
        INSERT INTO broker_activity
        (symbol,date,broker_id,broker_name,buy_qty,sell_qty,net_qty,
         buy_val,sell_val,net_val)
        VALUES (?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(symbol,date,broker_id) DO UPDATE SET
        buy_qty=excluded.buy_qty, sell_qty=excluded.sell_qty,
        net_qty=excluded.net_qty, buy_val=excluded.buy_val,
        sell_val=excluded.sell_val, net_val=excluded.net_val
    """, rows)
    conn.commit()
    saved = len(rows)
    conn.close()
    print(f"[broker_fetcher] Saved {saved} broker rows for {date_str}")
    return saved


def run(db_path=None) -> dict:
    """Main entry: fetch and save today broker data."""
    date_str = today()
    n = get_nepse_client()
    records = fetch_floorsheet(n)
    if not records:
        return {"date": date_str, "saved": 0, "status": "empty"}
    saved = save_broker_data(records, date_str, db_path)
    return {"date": date_str, "saved": saved, "status": "ok"}


if __name__ == "__main__":
    run()
