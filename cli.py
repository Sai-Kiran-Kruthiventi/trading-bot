#!/usr/bin/env python3
"""
cli.py — CLI entry point for the Binance Futures Testnet trading bot.

Usage examples:
  python cli.py place --symbol BTCUSDT --side BUY  --type MARKET --qty 0.01
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT  --qty 0.01 --price 95000
  python cli.py place --symbol ETHUSDT --side BUY  --type STOP_MARKET --qty 0.1 --stop-price 3000
  python cli.py account
  python cli.py orders --symbol BTCUSDT
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logger
from bot.orders import OrderManager

logger = setup_logger("trading_bot.cli")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_client() -> BinanceClient:
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    if not api_key or not api_secret:
        print(
            "[ERROR] BINANCE_API_KEY and BINANCE_API_SECRET environment variables must be set.\n"
            "  export BINANCE_API_KEY=your_key\n"
            "  export BINANCE_API_SECRET=your_secret",
            file=sys.stderr,
        )
        sys.exit(1)
    return BinanceClient(api_key, api_secret)


def _print_section(title: str, data: dict | list | str) -> None:
    print(f"\n{'='*50}")
    print(f"  {title}")
    print(f"{'='*50}")
    if isinstance(data, (dict, list)):
        print(json.dumps(data, indent=2))
    else:
        print(data)
    print()


# ---------------------------------------------------------------------------
# Sub-command handlers
# ---------------------------------------------------------------------------

def cmd_place(args: argparse.Namespace) -> None:
    """Place a new order."""
    client = _build_client()
    manager = OrderManager(client)

    # Print request summary
    _print_section("Order Request Summary", {
        "symbol": args.symbol.upper(),
        "side": args.side.upper(),
        "type": args.type.upper(),
        "quantity": args.qty,
        "price": args.price,
        "stop_price": args.stop_price,
        "time_in_force": args.tif,
        "reduce_only": args.reduce_only,
    })

    result = manager.place(
        symbol=args.symbol,
        side=args.side,
        order_type=args.type,
        quantity=args.qty,
        price=args.price,
        stop_price=args.stop_price,
        time_in_force=args.tif,
        reduce_only=args.reduce_only,
    )

    print(result.summary())

    if result.success:
        print("[SUCCESS] Order placed.")
        sys.exit(0)
    else:
        print(f"[FAILURE] {result.error}")
        sys.exit(1)


def cmd_account(args: argparse.Namespace) -> None:  # noqa: ARG001
    """Fetch and display futures account info."""
    client = _build_client()
    try:
        info = client.get_account_info()
        # Show a concise subset
        display = {
            "totalWalletBalance": info.get("totalWalletBalance"),
            "totalUnrealizedProfit": info.get("totalUnrealizedProfit"),
            "availableBalance": info.get("availableBalance"),
            "positions": [
                p for p in info.get("positions", [])
                if float(p.get("positionAmt", 0)) != 0
            ],
        }
        _print_section("Account Info", display)
    except BinanceAPIError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)


def cmd_orders(args: argparse.Namespace) -> None:
    """List open orders."""
    client = _build_client()
    try:
        orders = client.get_open_orders(symbol=args.symbol)
        _print_section(f"Open Orders{' for ' + args.symbol if args.symbol else ''}", orders)
    except BinanceAPIError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)


# ---------------------------------------------------------------------------
# Parser setup
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet trading bot",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # --- place ---
    p_place = sub.add_parser("place", help="Place a new futures order")
    p_place.add_argument("--symbol",     required=True,  help="Trading pair, e.g. BTCUSDT")
    p_place.add_argument("--side",       required=True,  choices=["BUY", "SELL", "buy", "sell"])
    p_place.add_argument("--type",       required=True,  choices=["MARKET", "LIMIT", "STOP_MARKET",
                                                                    "market", "limit", "stop_market"])
    p_place.add_argument("--qty",        required=True,  type=float, help="Order quantity")
    p_place.add_argument("--price",      default=None,   type=float, help="Limit price (LIMIT orders)")
    p_place.add_argument("--stop-price", dest="stop_price",
                                         default=None,   type=float, help="Stop price (STOP_MARKET orders)")
    p_place.add_argument("--tif",        default="GTC",  choices=["GTC", "IOC", "FOK", "GTX"],
                         help="Time in force (default: GTC)")
    p_place.add_argument("--reduce-only", dest="reduce_only", action="store_true",
                         help="Mark order as reduce-only")
    p_place.set_defaults(func=cmd_place)

    # --- account ---
    p_acct = sub.add_parser("account", help="Show futures account info")
    p_acct.set_defaults(func=cmd_account)

    # --- orders ---
    p_orders = sub.add_parser("orders", help="List open orders")
    p_orders.add_argument("--symbol", default=None, help="Filter by symbol")
    p_orders.set_defaults(func=cmd_orders)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
