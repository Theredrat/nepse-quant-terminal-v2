"""
paper/tracker.py - Trade history and performance tracking
"""
import sqlite3
from typing import List, Dict
from core.utils import today
from paper.portfolio import PAPER_DB, get_pnl


def get_trade_history(limit=50, db_path=None) -> List[Dict]:
    """Get recent trade history."""
    path = db_path or PAPER_DB
    conn = sqlite3.connect(path)
    rows = conn.execute("""
        SELECT symbol, action, quantity, price, amount, date, reason
        FROM paper_trades
        ORDER BY id DESC LIMIT ?
    """, (limit,)).fetchall()
    conn.close()

    return [{
        "symbol":   r[0],
        "action":   r[1],
        "quantity": r[2],
        "price":    r[3],
        "amount":   r[4],
        "date":     r[5],
        "reason":   r[6],
    } for r in rows]


def get_performance_summary(db_path=None) -> Dict:
    """Get overall performance summary."""
    path = db_path or PAPER_DB
    conn = sqlite3.connect(path)

    total_trades = conn.execute(
        "SELECT COUNT(*) FROM paper_trades"
    ).fetchone()[0]

    buy_count = conn.execute(
        "SELECT COUNT(*) FROM paper_trades WHERE action='BUY'"
    ).fetchone()[0]

    sell_count = conn.execute(
        "SELECT COUNT(*) FROM paper_trades WHERE action='SELL'"
    ).fetchone()[0]

    total_invested = conn.execute(
        "SELECT SUM(amount) FROM paper_trades WHERE action='BUY'"
    ).fetchone()[0] or 0

    total_returned = conn.execute(
        "SELECT SUM(amount) FROM paper_trades WHERE action='SELL'"
    ).fetchone()[0] or 0

    conn.close()

    pnl = get_pnl()

    return {
        "total_trades":   total_trades,
        "buy_count":      buy_count,
        "sell_count":     sell_count,
        "total_invested": total_invested,
        "total_returned": total_returned,
        "current_value":  pnl["portfolio_value"],
        "total_pnl":      pnl["total_pnl"],
        "total_pnl_pct":  pnl["total_pnl_pct"],
        "cash":           pnl["cash"],
    }


def print_portfolio():
    """Print portfolio summary to console."""
    from rich.console import Console
    from rich.table import Table
    from rich import box
    from core.utils import format_number

    console = Console()
    pnl = get_pnl()

    console.print(f"\n[bold cyan]Paper Portfolio[/bold cyan]")
    console.print(f"Cash: Rs {format_number(pnl['cash'])} | "
                  f"Total Value: Rs {format_number(pnl['portfolio_value'])} | "
                  f"P&L: [{'green' if pnl['total_pnl'] >= 0 else 'red'}]"
                  f"{pnl['total_pnl_pct']:+.1f}%[/]\n")

    if not pnl["positions"]:
        console.print("[dim]No open positions.[/dim]")
        return

    table = Table(box=box.SIMPLE, header_style="bold")
    table.add_column("Symbol")
    table.add_column("Qty")
    table.add_column("Avg Price")
    table.add_column("Current")
    table.add_column("P&L %")
    table.add_column("Value")

    for p in pnl["positions"]:
        color = "green" if p["pnl"] >= 0 else "red"
        table.add_row(
            p["symbol"],
            f"{p['quantity']:.0f}",
            f"{p['avg_price']:.2f}",
            f"{p['current_price']:.2f}",
            f"{p['pnl_pct']:+.1f}%",
            f"Rs {format_number(p['current_val'])}",
            style=color
        )

    console.print(table)
