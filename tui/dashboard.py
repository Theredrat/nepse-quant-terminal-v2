"""
tui/dashboard.py - Terminal UI Dashboard using Rich
"""
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text
from rich import box

from core.db import get_connection, get_latest_date
from core.utils import today, nepal_now, format_number
from scanner.regime import get_market_regime
from scanner.signals import smart_pick
from scanner.broker import get_whale_activity, momentum_hunter
from scanner.sector import get_sector_performance

console = Console()


def render_regime(regime: dict) -> Panel:
    """Render market regime panel."""
    score = regime["score"]
    label = regime["label"]

    color = {
        "UPTREND":   "green",
        "SIDEWAYS":  "yellow",
        "WEAK":      "orange3",
        "DOWNTREND": "red",
    }.get(label, "white")

    lines = Text()
    lines.append(f"  Regime: ", style="bold")
    lines.append(f"{label} ({score}/8)\n", style=f"bold {color}")
    lines.append(f"  Breadth:   {regime['breadth']}%\n")
    lines.append(f"  Vol Ratio: {regime['vol_ratio']}x\n")
    lines.append(f"  Slope:     {regime['slope']}%\n")
    lines.append(f"  MA200:     {regime['ma200_ratio']}\n")

    return Panel(lines, title="Market Regime", border_style=color)


def render_picks(signals: list) -> Panel:
    """Render top picks table."""
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
    table.add_column("Symbol", style="bold")
    table.add_column("Score")
    table.add_column("Reason")
    table.add_column("Price")

    for s in signals[:10]:
        color = "green" if s.score >= 7 else "yellow" if s.score >= 5 else "white"
        table.add_row(
            s.symbol,
            f"{s.score}",
            s.reason[:50],
            f"{s.price:.2f}" if s.price else "-",
            style=color
        )

    return Panel(table, title="Top Picks (Smart Pick)", border_style="cyan")


def render_whale(signals: list) -> Panel:
    """Render whale activity panel."""
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold magenta")
    table.add_column("Symbol", style="bold")
    table.add_column("Score")
    table.add_column("Activity")

    for s in signals[:8]:
        table.add_row(s.symbol, f"{s.score}", s.reason[:50])

    return Panel(table, title="Whale Activity", border_style="magenta")


def render_sectors(sectors: list) -> Panel:
    """Render sector performance panel."""
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold yellow")
    table.add_column("Sector")
    table.add_column("Return %")
    table.add_column("Stocks")

    for s in sectors[:8]:
        ret = s["avg_return"]
        color = "green" if ret > 0 else "red"
        table.add_row(
            s["sector"][:25],
            f"{ret:+.1f}%",
            str(s["stocks"]),
            style=color
        )

    return Panel(table, title="Sector Performance (20d)", border_style="yellow")


def run():
    """Main dashboard entry point."""
    console.clear()
    now = nepal_now()
    conn = get_connection()
    latest = get_latest_date(conn)

    console.print(
        f"\n[bold white]NEPSE Quant Terminal v2[/bold white] | "
        f"[dim]{now.strftime('%Y-%m-%d %H:%M')} NPT | Last data: {latest}[/dim]\n"
    )

    # Fetch data
    regime  = get_market_regime(conn)
    picks   = smart_pick(conn, top_n=10)
    whales  = get_whale_activity(conn, days=5)
    sectors = get_sector_performance(conn, days=20)
    conn.close()

    # Render
    console.print(Columns([
        render_regime(regime),
        render_sectors(sectors),
    ]))
    console.print(render_picks(picks))
    console.print(render_whale(whales))
    console.print("\n[dim]Research only. Not financial advice.[/dim]\n")


if __name__ == "__main__":
    run()
