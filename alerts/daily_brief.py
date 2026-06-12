"""
alerts/daily_brief.py - Morning brief + EOD summary
"""
from core.db import get_connection, get_latest_date
from core.utils import today, nepal_now
from scanner.signals import quick_pick, smart_pick
from scanner.regime import get_market_regime
from scanner.broker import momentum_hunter
from alerts.telegram import send_message


def morning_brief() -> str:
    """Generate morning brief message."""
    conn = get_connection()
    regime = get_market_regime(conn)
    signals = smart_pick(conn, top_n=5)
    latest = get_latest_date(conn)
    conn.close()

    lines = [
        f"<b>NEPSE Morning Brief — {today()}</b>",
        f"Last data: {latest}",
        f"",
        f"<b>Market: {regime['label']}</b> ({regime['score']}/8)",
        f"Breadth: {regime['breadth']}% | Vol: {regime['vol_ratio']}x",
        f"Slope: {regime['slope']}%",
        f"",
        f"<b>Top Picks:</b>",
    ]
    for s in signals:
        lines.append(f"• <b>{s.symbol}</b> {s.score} | {s.reason}")

    return "\n".join(lines)


def eod_summary() -> str:
    """Generate EOD summary message."""
    conn = get_connection()
    regime = get_market_regime(conn)
    momentum = momentum_hunter(conn, days=1)
    conn.close()

    lines = [
        f"<b>NEPSE EOD Summary — {today()}</b>",
        f"",
        f"<b>Market: {regime['label']}</b> ({regime['score']}/8)",
        f"",
        f"<b>Broker Momentum Today:</b>",
    ]
    for s in momentum[:5]:
        lines.append(f"• <b>{s.symbol}</b> | {s.reason}")

    return "\n".join(lines)


def send_morning_brief() -> bool:
    """Send morning brief to Telegram."""
    msg = morning_brief()
    return send_message(msg)


def send_eod_summary() -> bool:
    """Send EOD summary to Telegram."""
    msg = eod_summary()
    return send_message(msg)
