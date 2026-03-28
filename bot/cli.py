"""
cli.py
======
CLI entry point for the Binance Futures Testnet Trading Bot.

Usage examples
--------------
# MARKET order
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# LIMIT order
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000

# STOP_LIMIT order (bonus feature)
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 --price 64500 --stop-price 65000

# Interactive mode (bonus feature)
python cli.py --interactive
"""

import argparse
import logging
import os
import sys
from typing import Optional

from dotenv import load_dotenv

try:
    from .client import BinanceFuturesClient, BinanceAPIError, MissingCredentialsError
    from .orders import create_order
    from .validators import validate_all
except ImportError:
    from bot.client import BinanceFuturesClient, BinanceAPIError, MissingCredentialsError
    from bot.orders import create_order
    from bot.validators import validate_all

load_dotenv()

log = logging.getLogger("trading_bot.cli")

# ---------------------------------------------------------------------------
# Pretty-print helpers
# ---------------------------------------------------------------------------

RESET  = "\033[0m"
BOLD   = "\033[1m"
GREEN  = "\033[92m"
RED    = "\033[91m"
CYAN   = "\033[96m"
YELLOW = "\033[93m"
DIM    = "\033[2m"


def _banner(text: str, char: str = "=", width: int = 40) -> str:
    return f"{BOLD}{char * width}{RESET}\n{BOLD}  {text}{RESET}\n{BOLD}{char * width}{RESET}"


def print_order_summary(params: dict) -> None:
    """Print a formatted order summary to stdout."""
    print()
    print(_banner("ORDER SUMMARY"))
    print(f"  {CYAN}Symbol   :{RESET}  {params['symbol']}")
    print(f"  {CYAN}Side     :{RESET}  {params['side']}")
    print(f"  {CYAN}Type     :{RESET}  {params['order_type']}")
    print(f"  {CYAN}Quantity :{RESET}  {params['quantity']}")
    if params.get("price"):
        print(f"  {CYAN}Price    :{RESET}  {params['price']}")
    if params.get("stop_price"):
        print(f"  {CYAN}Stop Px  :{RESET}  {params['stop_price']}")
    print()


def print_response(response: dict) -> None:
    """Print the Binance API response in a human-friendly format."""
    print(_banner("RESPONSE"))
    print(f"  {CYAN}Order ID     :{RESET}  {response.get('orderId', 'N/A')}")
    print(f"  {CYAN}Status       :{RESET}  {response.get('status', 'N/A')}")
    print(f"  {CYAN}Executed Qty :{RESET}  {response.get('executedQty', '0')}")

    avg_price = response.get("avgPrice") or response.get("price", "N/A")
    print(f"  {CYAN}Avg Price    :{RESET}  {avg_price}")

    client_order_id = response.get("clientOrderId", "")
    if client_order_id:
        print(f"  {DIM}Client OID   :  {client_order_id}{RESET}")
    print()
    print(f"  {GREEN}{BOLD}✅  Order executed successfully{RESET}")
    print()


def print_error(message: str) -> None:
    """Print a formatted error message."""
    print()
    print(f"  {RED}{BOLD}❌  Error: {message}{RESET}")
    print()


# ---------------------------------------------------------------------------
# Interactive mode (BONUS FEATURE — Typer-style prompts via built-ins)
# ---------------------------------------------------------------------------

def _prompt(label: str, default: Optional[str] = None, required: bool = True) -> str:
    suffix = f" [{default}]" if default else ""
    while True:
        value = input(f"  {CYAN}{label}{suffix}:{RESET} ").strip()
        if not value and default:
            return default
        if value or not required:
            return value
        print(f"  {YELLOW}⚠  {label} is required.{RESET}")


def interactive_mode() -> argparse.Namespace:
    """
    Launch an interactive prompt session to collect order parameters.

    Returns:
        argparse.Namespace populated with the collected values.
    """
    print()
    print(_banner("INTERACTIVE ORDER ENTRY", char="─"))
    print(f"  {DIM}Leave blank to accept [default] values.{RESET}\n")

    symbol     = _prompt("Symbol     (e.g. BTCUSDT)", required=True).upper()
    side       = _prompt("Side       (BUY / SELL)", required=True).upper()
    order_type = _prompt("Order Type (MARKET / LIMIT / STOP_LIMIT)", default="MARKET").upper()

    qty_raw    = _prompt("Quantity   (e.g. 0.01)", required=True)
    try:
        quantity = float(qty_raw)
    except ValueError:
        print(f"  {RED}Invalid quantity '{qty_raw}'.{RESET}")
        sys.exit(1)

    price      = None
    stop_price = None

    if order_type in ("LIMIT", "STOP_LIMIT"):
        price_raw = _prompt("Limit Price", required=True)
        try:
            price = float(price_raw)
        except ValueError:
            print(f"  {RED}Invalid price '{price_raw}'.{RESET}")
            sys.exit(1)

    if order_type == "STOP_LIMIT":
        sp_raw = _prompt("Stop Trigger Price", required=True)
        try:
            stop_price = float(sp_raw)
        except ValueError:
            print(f"  {RED}Invalid stop price '{sp_raw}'.{RESET}")
            sys.exit(1)

    ns = argparse.Namespace(
        symbol=symbol,
        side=side,
        type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
        interactive=True,
    )
    return ns


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description=(
            "Binance USDT-M Futures Testnet Trading Bot\n"
            "Place MARKET, LIMIT, or STOP_LIMIT orders from the command line."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01\n"
            "  python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3200\n"
            "  python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \\\n"
            "                --quantity 0.01 --price 64500 --stop-price 65000\n"
            "  python cli.py --interactive\n"
        ),
    )

    parser.add_argument("--symbol",     "-s", type=str,   help="Trading pair symbol (e.g. BTCUSDT)")
    parser.add_argument("--side",             type=str,   help="Order side: BUY or SELL")
    parser.add_argument("--type",       "-t", type=str,   help="Order type: MARKET, LIMIT, STOP_LIMIT",
                        dest="type")
    parser.add_argument("--quantity",   "-q", type=float, help="Asset quantity (must be > 0)")
    parser.add_argument("--price",      "-p", type=float, help="Limit price (required for LIMIT / STOP_LIMIT)",
                        default=None)
    parser.add_argument("--stop-price",       type=float, help="Stop trigger price (required for STOP_LIMIT)",
                        dest="stop_price", default=None)
    parser.add_argument("--interactive", "-i", action="store_true",
                        help="Launch interactive prompt mode")
    parser.add_argument("--log-level",  type=str, default="INFO",
                        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        help="Logging verbosity (default: INFO)")

    return parser


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Parse arguments, validate inputs, submit the order, and display results."""
    parser = build_parser()
    args   = parser.parse_args()

    # ── Configure log level from CLI ───────────────────────────────────────
    logging.getLogger("trading_bot").setLevel(
        getattr(logging, args.log_level.upper(), logging.INFO)
    )

    # ── Interactive mode ────────────────────────────────────────────────────
    if args.interactive:
        args = interactive_mode()

    # ── Validate required non-interactive args ──────────────────────────────
    missing = []
    for field in ("symbol", "side", "type", "quantity"):
        if getattr(args, field, None) is None:
            missing.append(f"--{field}")
    if missing:
        parser.print_usage()
        print_error(f"Missing required arguments: {', '.join(missing)}")
        sys.exit(2)

    # ── Validate inputs ─────────────────────────────────────────────────────
    try:
        params = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        print_error(str(exc))
        log.warning("Validation failed: %s", exc)
        sys.exit(2)

    # ── Print order summary ─────────────────────────────────────────────────
    print_order_summary(params)

    # ── Initialise client ───────────────────────────────────────────────────
    try:
        client = BinanceFuturesClient()
    except MissingCredentialsError as exc:
        print_error(str(exc))
        log.error("Missing credentials: %s", exc)
        sys.exit(1)

    # ── Submit order ────────────────────────────────────────────────────────
    try:
        response = create_order(
            client=client,
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
            stop_price=params["stop_price"],
        )
    except BinanceAPIError as exc:
        print_error(f"Binance API error — {exc.message}  (code {exc.code}, HTTP {exc.status_code})")
        log.error("Order failed: %s", exc)
        sys.exit(1)
    except Exception as exc:
        print_error(f"Unexpected error: {exc}")
        log.exception("Unhandled exception during order placement")
        sys.exit(1)

    # ── Print response ──────────────────────────────────────────────────────
    print_response(response)


if __name__ == "__main__":
    main()
