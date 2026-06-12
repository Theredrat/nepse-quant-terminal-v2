"""
tests/test_paper.py - Paper trading tests
"""
import pytest
import tempfile
import os
from paper.portfolio import init_paper_db, buy, sell, get_portfolio, get_cash


def make_paper_db():
    """Create temp paper DB."""
    f = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp = f.name
    f.close()
    init_paper_db(tmp)
    return tmp


def test_initial_cash():
    tmp = make_paper_db()
    try:
        cash = get_cash(tmp)
        assert cash == 1_000_000
    finally:
        os.unlink(tmp)


def test_buy_order():
    tmp = make_paper_db()
    try:
        result = buy("NABIL", 100, 1200, "Test buy", tmp)
        assert result["status"] == "ok"
        assert result["symbol"] == "NABIL"
        assert result["amount"] == 120_000

        # Cash reduced
        cash = get_cash(tmp)
        assert cash == 880_000
    finally:
        os.unlink(tmp)


def test_buy_insufficient_cash():
    tmp = make_paper_db()
    try:
        result = buy("NABIL", 10000, 1200, "Big buy", tmp)
        assert result["status"] == "error"
    finally:
        os.unlink(tmp)


def test_sell_order():
    tmp = make_paper_db()
    try:
        buy("NABIL", 100, 1200, "Buy first", tmp)
        result = sell("NABIL", 50, 1300, "Test sell", tmp)
        assert result["status"] == "ok"
        assert result["pnl"] == 5000  # (1300-1200)*50

        # Portfolio updated
        port = get_portfolio(tmp)
        assert len(port) == 1
        assert port[0]["quantity"] == 50
    finally:
        os.unlink(tmp)


def test_sell_all():
    tmp = make_paper_db()
    try:
        buy("NABIL", 100, 1200, "Buy", tmp)
        sell("NABIL", 100, 1300, "Sell all", tmp)
        port = get_portfolio(tmp)
        assert len(port) == 0
    finally:
        os.unlink(tmp)


def test_sell_insufficient():
    tmp = make_paper_db()
    try:
        result = sell("NABIL", 100, 1200, "No shares", tmp)
        assert result["status"] == "error"
    finally:
        os.unlink(tmp)


def test_portfolio_tracking():
    tmp = make_paper_db()
    try:
        buy("NABIL", 100, 1200, "Buy 1", tmp)
        buy("NABIL", 100, 1400, "Buy 2", tmp)
        port = get_portfolio(tmp)
        assert len(port) == 1
        assert port[0]["quantity"] == 200
        assert port[0]["avg_price"] == 1300.0
    finally:
        os.unlink(tmp)
