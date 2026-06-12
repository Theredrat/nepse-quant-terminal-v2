"""
alerts/telegram.py - Telegram notification system
"""
import requests
from core.config import TELEGRAM_TOKEN, TELEGRAM_CHAT


def send_message(message: str, token=None, chat=None) -> bool:
    """Send message to Telegram."""
    t = token or TELEGRAM_TOKEN
    c = chat  or TELEGRAM_CHAT
    if not t or not c:
        print("[telegram] No token/chat configured.")
        return False
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{t}/sendMessage",
            json={"chat_id": c, "text": message, "parse_mode": "HTML"},
            timeout=10
        )
        return r.status_code == 200
    except Exception as e:
        print(f"[telegram] Error: {e}")
        return False


def send_signals(signals: list, title: str) -> bool:
    """Send signal list to Telegram."""
    if not signals:
        return False
    lines = [f"<b>{title}</b>\n"]
    for s in signals[:10]:
        lines.append(f"• <b>{s.symbol}</b> score={s.score} | {s.reason}")
    return send_message("\n".join(lines))


def send_regime(regime: dict) -> bool:
    """Send market regime update."""
    msg = (
        f"<b>Market Regime: {regime['label']}</b> ({regime['score']}/8)\n"
        f"Breadth: {regime['breadth']}% | Vol: {regime['vol_ratio']}x\n"
        f"Slope: {regime['slope']}% | MA200: {regime['ma200_ratio']}"
    )
    return send_message(msg)
