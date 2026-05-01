#!/usr/bin/env python3
"""
Binance Futures Testnet Trading Bot — CLI Entry Point.

Provides a clean command-line interface for placing MARKET, LIMIT,
and STOP_LIMIT orders on Binance Futures Testnet (USDT-M).

Usage examples:
    python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
    python cli.py order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500
    python cli.py order --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.001 --price 100000 --stop-price 99500
    python cli.py ping
    python cli.py price --symbol BTCUSDT
"""

import os
import sys

# Fix Windows console encoding for Unicode (emojis, box-drawing chars)
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import click
from dotenv import load_dotenv

# Ensure the project root is on the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.logging_config import setup_logging
from bot.client import BinanceClient, BinanceAPIError
from bot.validators import validate_order, ValidationError
from bot.orders import place_order, format_order_summary, format_order_response


# ── Load environment variables ──────────────────────────────────────
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))


def _get_client() -> BinanceClient:
    """Create and return an authenticated BinanceClient."""
    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")

    if not api_key or not api_secret:
        click.secho(
            "ERROR: BINANCE_API_KEY and BINANCE_API_SECRET must be set in .env file.",
            fg="red",
            bold=True,
        )
        sys.exit(1)

    return BinanceClient(api_key, api_secret)


# ── CLI Group ───────────────────────────────────────────────────────

@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose (DEBUG) logging.")
def cli(verbose: bool):
    """
    Binance Futures Testnet Trading Bot

    Place MARKET, LIMIT, and STOP_LIMIT orders on the Binance
    Futures Testnet (USDT-M) via the command line.
    """
    setup_logging(verbose=verbose)


# ── Order Command ───────────────────────────────────────────────────

@cli.command()
@click.option("--symbol", "-s", required=True, help="Trading pair symbol (e.g., BTCUSDT).")
@click.option(
    "--side",
    required=True,
    type=click.Choice(["BUY", "SELL"], case_sensitive=False),
    help="Order side: BUY or SELL.",
)
@click.option(
    "--type", "order_type",
    required=True,
    type=click.Choice(["MARKET", "LIMIT", "STOP_LIMIT"], case_sensitive=False),
    help="Order type: MARKET, LIMIT, or STOP_LIMIT.",
)
@click.option("--quantity", "-q", required=True, type=float, help="Order quantity.")
@click.option("--price", "-p", type=float, default=None, help="Limit price (required for LIMIT/STOP_LIMIT).")
@click.option("--stop-price", type=float, default=None, help="Stop price (required for STOP_LIMIT).")
def order(symbol: str, side: str, order_type: str, quantity: float, price: float, stop_price: float):
    """Place an order on Binance Futures Testnet."""

    logger = setup_logging()

    click.echo()
    click.secho("🤖 Binance Futures Testnet Trading Bot", fg="cyan", bold=True)
    click.secho("=" * 46, fg="cyan")
    click.echo()

    # ── Step 1: Validate inputs ──
    try:
        params = validate_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except ValidationError as e:
        click.secho(f"❌ Validation Error: {e}", fg="red", bold=True)
        logger.error("Validation failed: %s", str(e))
        sys.exit(1)

    # ── Step 2: Show order summary ──
    summary = format_order_summary(params)
    click.echo(summary)
    click.echo()

    # ── Step 3: Connect and place order ──
    client = _get_client()

    try:
        # Connectivity check
        if not client.ping():
            click.secho("❌ Cannot reach Binance API. Check your connection.", fg="red")
            sys.exit(1)

        click.secho("⏳ Sending order to Binance Futures Testnet...", fg="yellow")
        click.echo()

        response = place_order(client, params)

        # ── Step 4: Display response ──
        response_display = format_order_response(response)
        click.echo(response_display)
        click.echo()

        status = response.get("status", "UNKNOWN")
        if status in ("FILLED", "NEW", "PARTIALLY_FILLED"):
            click.secho(f"✅ Order {status} successfully!", fg="green", bold=True)
        else:
            click.secho(f"⚠️  Order status: {status}", fg="yellow", bold=True)

    except BinanceAPIError as e:
        click.secho(f"❌ Binance API Error: {e.message} (code: {e.code})", fg="red", bold=True)
        logger.error("API error during order placement: %s", str(e))
        sys.exit(1)

    except Exception as e:
        click.secho(f"❌ Unexpected Error: {e}", fg="red", bold=True)
        logger.exception("Unexpected error during order placement")
        sys.exit(1)

    click.echo()


# ── Ping Command ────────────────────────────────────────────────────

@cli.command()
def ping():
    """Test connectivity to the Binance API."""
    setup_logging()

    click.echo()
    click.secho("🏓 Pinging Binance Futures Testnet...", fg="cyan")

    client = _get_client()

    if client.ping():
        server_time = client.get_server_time()
        click.secho("✅ API is reachable!", fg="green", bold=True)
        click.echo(f"   Server time: {server_time.get('serverTime', 'N/A')}")
    else:
        click.secho("❌ API is not reachable.", fg="red", bold=True)
        sys.exit(1)

    click.echo()


# ── Price Command ───────────────────────────────────────────────────

@cli.command()
@click.option("--symbol", "-s", required=True, help="Trading pair symbol (e.g., BTCUSDT).")
def price(symbol: str):
    """Fetch the latest price for a trading pair."""
    setup_logging()

    click.echo()
    client = _get_client()

    try:
        ticker = client.get_ticker_price(symbol.upper())
        click.secho(f"💰 {ticker['symbol']}: {ticker['price']}", fg="green", bold=True)
    except BinanceAPIError as e:
        click.secho(f"❌ Error: {e.message}", fg="red", bold=True)
        sys.exit(1)

    click.echo()


# ── Account Command ────────────────────────────────────────────────

@cli.command()
def account():
    """Show testnet account balance summary."""
    setup_logging()

    click.echo()
    click.secho("📊 Fetching account information...", fg="cyan")
    click.echo()

    client = _get_client()

    try:
        info = client.get_account_info()
        assets = info.get("assets", [])

        # Show only assets with non-zero balance
        has_balance = False
        for asset in assets:
            wallet_bal = float(asset.get("walletBalance", 0))
            if wallet_bal > 0:
                has_balance = True
                click.echo(
                    f"  {asset['asset']:>8s}  |  "
                    f"Balance: {wallet_bal:>14.4f}  |  "
                    f"Unrealized PnL: {float(asset.get('unrealizedProfit', 0)):>12.4f}"
                )

        if not has_balance:
            click.secho("  No assets with positive balance found.", fg="yellow")

    except BinanceAPIError as e:
        click.secho(f"❌ Error: {e.message}", fg="red", bold=True)
        sys.exit(1)

    click.echo()


# ── Open Orders Command ────────────────────────────────────────────

@cli.command(name="open-orders")
@click.option("--symbol", "-s", default=None, help="Filter by symbol (optional).")
def open_orders(symbol: str):
    """List all open orders."""
    setup_logging()

    click.echo()
    click.secho("📋 Fetching open orders...", fg="cyan")
    click.echo()

    client = _get_client()

    try:
        orders = client.get_open_orders(symbol=symbol.upper() if symbol else None)

        if not orders:
            click.secho("  No open orders found.", fg="yellow")
        else:
            for o in orders:
                click.echo(
                    f"  #{o['orderId']}  |  {o['symbol']}  |  "
                    f"{o['side']} {o['type']}  |  "
                    f"Qty: {o['origQty']}  |  Price: {o.get('price', 'N/A')}  |  "
                    f"Status: {o['status']}"
                )

    except BinanceAPIError as e:
        click.secho(f"❌ Error: {e.message}", fg="red", bold=True)
        sys.exit(1)

    click.echo()


# ── Cancel Order Command ───────────────────────────────────────────

@cli.command(name="cancel")
@click.option("--symbol", "-s", required=True, help="Trading pair symbol.")
@click.option("--order-id", "-i", required=True, type=int, help="Order ID to cancel.")
def cancel(symbol: str, order_id: int):
    """Cancel an active order."""
    setup_logging()

    click.echo()
    client = _get_client()

    try:
        result = client.cancel_order(symbol.upper(), order_id)
        click.secho(f"✅ Order #{order_id} cancelled successfully.", fg="green", bold=True)
        click.echo(f"   Status: {result.get('status', 'N/A')}")
    except BinanceAPIError as e:
        click.secho(f"❌ Error: {e.message}", fg="red", bold=True)
        sys.exit(1)

    click.echo()


# ── Entry point ─────────────────────────────────────────────────────

if __name__ == "__main__":
    cli()
