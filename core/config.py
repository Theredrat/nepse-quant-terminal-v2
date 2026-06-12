"""
core/config.py - Central configuration
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.parent

# Paths
DB_PATH = Path(os.getenv("NEPSE_DB", str(BASE_DIR / "data" / "nepse_market_data.db")))
LOG_DIR        = BASE_DIR / "logs"
DATA_DIR       = BASE_DIR / "data"

# Telegram
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT  = os.getenv("TELEGRAM_CHAT", "")

# Scanner
MIN_VOLUME     = 0  # Stock volume in shares, not rupees   # 100M min volume filter
EQUITY_ONLY    = True

# Whale brokers
WHALE_BROKERS  = {
    58: "Naasa Securities",
    41: "Linch Stock Market",
    34: "Vision Securities",
    52: "Sundhara Securities",
}

# Trading days (Nepal: Sun-Thu)
TRADING_DAYS   = {0, 1, 2, 3, 6}  # Mon-Thu + Sun
