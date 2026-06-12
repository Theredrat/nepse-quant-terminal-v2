"""
scanner/broker.py - Broker/whale analysis
"""
from typing import List, Dict
from core.config import WHALE_BROKERS
from scanner.base import Signal


def get_whale_activity(conn, days=5) -> List[Signal]:
    """Track whale broker accumulation."""
    signals = []
    whale_ids = list(WHALE_BROKERS.keys())
    placeholders = ",".join("?" * len(whale_ids))

    rows = conn.execute(f"""
        SELECT symbol,
               SUM(CASE WHEN CAST(broker_id AS INTEGER) IN ({placeholders})
                   THEN net_val ELSE 0 END) as whale_net,
               SUM(net_val) as total_net,
               COUNT(DISTINCT date) as active_days
        FROM broker_activity
        WHERE date >= date('now', '-' || ? || ' days')
        AND net_val != 0
        GROUP BY symbol
        HAVING whale_net > 0
        ORDER BY whale_net DESC
        LIMIT 30
    """, (*whale_ids, days)).fetchall()

    for r in rows:
        sym        = r[0]
        whale_net  = r[1] or 0
        total_net  = r[2] or 0
        active_days = r[3] or 0

        score = 0.0
        reason = []

        if whale_net > 5_000_000:
            score += 3.0
            reason.append(f"whale +Rs{whale_net/1e6:.1f}M")
        elif whale_net > 1_000_000:
            score += 2.0
            reason.append(f"whale +Rs{whale_net/1e6:.1f}M")

        if total_net > 0:
            score += 1.0
            reason.append("market+ too")

        if active_days >= 3:
            score += 1.5
            reason.append(f"{active_days}d consistent")

        if score >= 3.0:
            signals.append(Signal(
                symbol=sym,
                signal_type="BUY",
                score=round(score, 1),
                reason=" | ".join(reason),
            ))

    return signals


def get_broker_summary(conn, symbol: str, days=10) -> Dict:
    """Get broker activity summary for a symbol."""
    rows = conn.execute("""
        SELECT broker_id, SUM(buy_val) as bought,
               SUM(sell_val) as sold, SUM(net_val) as net
        FROM broker_activity
        WHERE symbol=? AND date >= date('now', '-' || ? || ' days')
        GROUP BY broker_id
        ORDER BY ABS(net) DESC
        LIMIT 10
    """, (symbol, days)).fetchall()

    buyers  = []
    sellers = []
    for r in rows:
        bid = str(r[0])
        net = r[3] or 0
        name = WHALE_BROKERS.get(int(bid), f"Broker {bid}") if bid.isdigit() else bid
        entry = {"broker": name, "id": bid, "net": net,
                 "bought": r[1] or 0, "sold": r[2] or 0}
        if net > 0:
            buyers.append(entry)
        else:
            sellers.append(entry)

    return {
        "symbol":  symbol,
        "buyers":  buyers[:5],
        "sellers": sellers[:5],
        "days":    days,
    }


def momentum_hunter(conn, days=5) -> List[Signal]:
    """Option 17f - Find stocks with consistent broker buying."""
    signals = []

    rows = conn.execute("""
        SELECT symbol,
               COUNT(DISTINCT date) as buy_days,
               SUM(net_val) as total_net,
               COUNT(DISTINCT broker_id) as broker_count
        FROM broker_activity
        WHERE date >= date('now', '-' || ? || ' days')
        AND net_val > 0
        GROUP BY symbol
        HAVING buy_days >= 2 AND total_net > 500000
        ORDER BY total_net DESC
        LIMIT 20
    """, (days,)).fetchall()

    for r in rows:
        sym          = r[0]
        buy_days     = r[1]
        total_net    = r[2] or 0
        broker_count = r[3]

        score = 0.0
        reason = []

        if buy_days >= 4:
            score += 3.0
        elif buy_days >= 3:
            score += 2.0
        else:
            score += 1.0
        reason.append(f"{buy_days}d buying")

        if total_net > 5_000_000:
            score += 2.0
        elif total_net > 1_000_000:
            score += 1.0
        reason.append(f"net +Rs{total_net/1e6:.1f}M")

        if broker_count >= 3:
            score += 1.5
            reason.append(f"{broker_count} brokers")

        signals.append(Signal(
            symbol=sym,
            signal_type="WATCH",
            score=round(score, 1),
            reason=" | ".join(reason),
        ))

    signals.sort(key=lambda x: x.score, reverse=True)
    return signals
