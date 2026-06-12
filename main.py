"""
main.py - NEPSE Quant Terminal v2
"""
import sys
from rich.console import Console
from rich.panel import Panel

console = Console()


def print_menu():
    console.print(Panel("""
[bold cyan]NEPSE Quant Terminal v2[/bold cyan]

[bold]--- MARKET ---[/bold]
  1. Market Regime
  2. Quick Pick
  3. Smart Pick
  4. Sector Performance

[bold]--- BROKER ---[/bold]
  5. Whale Activity
  6. Momentum Hunter

[bold]--- PORTFOLIO ---[/bold]
  7. Paper Portfolio
  8. Buy (paper)
  9. Sell (paper)

[bold]--- DASHBOARD ---[/bold]
  10. Full Dashboard

[bold]--- DATA ---[/bold]
  11. Fetch Today Data
  12. Data Health Check

  0. Exit
""", title="Menu", border_style="cyan"))


def run_option(choice, conn):
    from core.utils import format_number

    if choice == "1":
        from scanner.regime import get_market_regime
        r = get_market_regime(conn)
        console.print(f"\n[bold]Market Regime:[/bold] {r['label']} ({r['score']}/8)")
        console.print(f"Breadth: {r['breadth']}% | Vol: {r['vol_ratio']}x | Slope: {r['slope']}%")

    elif choice == "2":
        from scanner.signals import quick_pick
        signals = quick_pick(conn, top_n=15)
        console.print(f"\n[bold cyan]Quick Pick — {len(signals)} signals[/bold cyan]")
        for s in signals:
            console.print(f"  {s.symbol:10} score={s.score} | {s.reason}")

    elif choice == "3":
        from scanner.signals import smart_pick
        signals = smart_pick(conn, top_n=15)
        console.print(f"\n[bold cyan]Smart Pick — {len(signals)} signals[/bold cyan]")
        for s in signals:
            console.print(f"  {s.symbol:10} score={s.score} | {s.reason}")

    elif choice == "4":
        from scanner.sector import get_sector_performance
        sectors = get_sector_performance(conn, days=20)
        console.print(f"\n[bold yellow]Sector Performance (20d)[/bold yellow]")
        for s in sectors:
            color = "green" if s["avg_return"] > 0 else "red"
            console.print(f"  [{color}]{s['avg_return']:+.1f}%[/{color}]  {s['sector']}")

    elif choice == "5":
        from scanner.broker import get_whale_activity
        signals = get_whale_activity(conn, days=5)
        console.print(f"\n[bold magenta]Whale Activity[/bold magenta]")
        for s in signals:
            console.print(f"  {s.symbol:10} score={s.score} | {s.reason}")

    elif choice == "6":
        from scanner.broker import momentum_hunter
        signals = momentum_hunter(conn, days=5)
        console.print(f"\n[bold magenta]Momentum Hunter[/bold magenta]")
        for s in signals:
            console.print(f"  {s.symbol:10} score={s.score} | {s.reason}")

    elif choice == "7":
        from paper.tracker import print_portfolio
        print_portfolio()

    elif choice == "8":
        sym = console.input("[cyan]Symbol: [/cyan]").upper().strip()
        qty = float(console.input("[cyan]Quantity: [/cyan]"))
        prc = float(console.input("[cyan]Price: [/cyan]"))
        from paper.portfolio import buy
        result = buy(sym, qty, prc, "Manual buy")
        if result["status"] == "ok":
            console.print(f"[green]Bought {qty} {sym} @ {prc}[/green]")
        else:
            console.print(f"[red]{result['msg']}[/red]")

    elif choice == "9":
        sym = console.input("[cyan]Symbol: [/cyan]").upper().strip()
        qty = float(console.input("[cyan]Quantity: [/cyan]"))
        prc = float(console.input("[cyan]Price: [/cyan]"))
        from paper.portfolio import sell
        result = sell(sym, qty, prc, "Manual sell")
        if result["status"] == "ok":
            console.print(f"[green]Sold {qty} {sym} @ {prc} | P&L: {result['pnl']:.0f}[/green]")
        else:
            console.print(f"[red]{result['msg']}[/red]")

    elif choice == "10":
        from tui.dashboard import run
        run()

    elif choice == "11":
        from core.utils import nepal_now, is_trading_day
        if not is_trading_day():
            console.print("[yellow]Not a trading day.[/yellow]")
            return
        now = nepal_now()
        if now.hour < 15:
            console.print(f"[yellow]Market not closed yet ({now.strftime('%H:%M')} NPT). Run after 3 PM.[/yellow]")
            return
        from ingestion.daily_run import run as fetch
        fetch()

    elif choice == "12":
        from core.db import get_latest_date, get_all_symbols
        latest = get_latest_date(conn)
        symbols = get_all_symbols(conn)
        r = conn.execute(
            "SELECT MIN(date), COUNT(DISTINCT date) FROM stock_prices WHERE close>0"
        ).fetchone()
        console.print(f"\n[bold]Data Health[/bold]")
        console.print(f"  Symbols:      {len(symbols)}")
        console.print(f"  Date range:   {r[0]} to {latest}")
        console.print(f"  Trading days: {r[1]}")


def main():
    from core.db import get_connection
    from paper.portfolio import init_paper_db

    init_paper_db()
    conn = get_connection()

    console.print("\n[bold cyan]NEPSE Quant Terminal v2[/bold cyan] — Starting...\n")

    while True:
        print_menu()
        choice = console.input("[bold]Pick option: [/bold]").strip()

        if choice == "0":
            console.print("[dim]Goodbye![/dim]")
            break

        try:
            run_option(choice, conn)
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")

        console.input("\n[dim]Press Enter to continue...[/dim]")

    conn.close()


if __name__ == "__main__":
    main()
