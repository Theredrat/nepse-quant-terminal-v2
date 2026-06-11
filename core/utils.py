"""
core/utils.py - Shared helper functions
"""
import datetime
from typing import Optional


def today() -> str:
    """Get today as ISO string."""
    return datetime.date.today().isoformat()


def days_ago(n: int) -> str:
    """Get date n days ago as ISO string."""
    return (datetime.date.today() - datetime.timedelta(days=n)).isoformat()


def is_trading_day() -> bool:
    """Check if today is a NEPSE trading day (Sun-Thu)."""
    from core.config import TRADING_DAYS
    return datetime.date.today().weekday() in TRADING_DAYS


def pct_change(old: float, new: float) -> float:
    """Calculate percentage change."""
    if not old:
        return 0.0
    return round((new - old) / old * 100, 2)


def format_number(n: float) -> str:
    """Format large numbers nicely."""
    if n >= 1_000_000_000:
        return f"{n/1_000_000_000:.1f}B"
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return str(round(n, 2))


def nepal_now() -> datetime.datetime:
    """Get current Nepal time (UTC+5:45)."""
    utc = datetime.datetime.utcnow()
    nepal_offset = datetime.timezone(datetime.timedelta(hours=5, minutes=45))
    return utc.replace(tzinfo=datetime.timezone.utc).astimezone(nepal_offset)
