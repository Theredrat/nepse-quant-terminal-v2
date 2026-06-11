"""
ingestion/daily_run.py - Master daily data ingestion
Run this after market close (3 PM Nepal time)
"""
import sys
from core.utils import today, nepal_now, is_trading_day


def run():
    now = nepal_now()
    date_str = today()

    print(f"[daily_run] NEPSE Data Ingestion - {date_str} {now.strftime('%H:%M')} NPT")

    if not is_trading_day():
        print("[daily_run] Not a trading day - skipping.")
        return

    if now.hour < 15:
        print(f"[daily_run] Market not closed yet ({now.strftime('%H:%M')} NPT) - run after 3 PM.")
        return

    # Step 1: Price data
    print("\n[Step 1] Fetching price data...")
    from ingestion.price_fetcher import run as fetch_prices
    result = fetch_prices()
    print(f"  Status: {result['status']} | Saved: {result['saved']} rows")

    # Step 2: Broker data
    print("\n[Step 2] Fetching broker/floorsheet data...")
    from ingestion.broker_fetcher import run as fetch_broker
    result = fetch_broker()
    print(f"  Status: {result['status']} | Saved: {result['saved']} rows")

    print(f"\n[daily_run] Done! Data for {date_str} saved.")


if __name__ == "__main__":
    run()
