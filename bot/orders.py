"""
orders.py
=========
Order-creation logic for the Binance Futures Testnet Trading Bot.

Supports
--------
- MARKET orders
- LIMIT orders  (GTC time-in-force)
- STOP_LIMIT orders (Bonus feature: stop + limit trigger)
"""

import logging
from typing import Any, Dict, Optional

try:
    from .client import BinanceFuturesClient
except ImportError:
    from bot.client import BinanceFuturesClient

log = logging.getLogger("trading_bot.orders")


# ---------------------------------------------------------------------------
# Payload builders (pure functions — easy to unit-test)
# ---------------------------------------------------------------------------

def _build_market_payload(symbol: str, side: str, quantity: float) -> Dict[str, Any]:
    """Return the raw parameter dict for a MARKET order."""
    return {
        "symbol":   symbol,
        "side":     side,
        "type":     "MARKET",
        "quantity": quantity,
    }


def _build_limit_payload(
    symbol: str, side: str, quantity: float, price: float
) -> Dict[str, Any]:
    """Return the raw parameter dict for a LIMIT GTC order."""
    return {
        "symbol":      symbol,
        "side":        side,
        "type":        "LIMIT",
        "quantity":    quantity,
        "price":       price,
        "timeInForce": "GTC",   # Good Till Cancelled
    }


def _build_stop_limit_payload(
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    stop_price: float,
) -> Dict[str, Any]:
    """
    Return the raw parameter dict for a STOP_MARKET / STOP order.

    Binance Futures uses:
        type=STOP          → stop-limit (requires price + stopPrice)
        type=STOP_MARKET   → stop-market (requires stopPrice only)

    We implement the stop-limit variant here (BONUS FEATURE).
    """
    return {
        "symbol":      symbol,
        "side":        side,
        "type":        "STOP",          # STOP = stop-limit on Binance Futures
        "quantity":    quantity,
        "price":       price,           # limit price executed after trigger
        "stopPrice":   stop_price,      # trigger price
        "timeInForce": "GTC",
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Build the appropriate payload for the given order type and submit it.

    Args:
        client:     Authenticated BinanceFuturesClient instance.
        symbol:     Trading pair, e.g. 'BTCUSDT'.
        side:       'BUY' or 'SELL'.
        order_type: 'MARKET', 'LIMIT', or 'STOP_LIMIT'.
        quantity:   Asset quantity to trade.
        price:      Limit price (LIMIT / STOP_LIMIT only).
        stop_price: Stop-trigger price (STOP_LIMIT only).

    Returns:
        Parsed API response dict from Binance.

    Raises:
        ValueError:      If required parameters for the given order type are missing.
        BinanceAPIError: Propagated from the client on API failures.
    """
    ot = order_type.upper()

    log.info(
        "Creating %s order | symbol=%s | side=%s | qty=%s | price=%s | stop_price=%s",
        ot, symbol, side, quantity, price, stop_price,
    )

    if ot == "MARKET":
        payload = _build_market_payload(symbol, side, quantity)

    elif ot == "LIMIT":
        if price is None:
            raise ValueError("price is required for LIMIT orders.")
        payload = _build_limit_payload(symbol, side, quantity, price)

    elif ot == "STOP_LIMIT":
        if price is None or stop_price is None:
            raise ValueError("Both price and stop_price are required for STOP_LIMIT orders.")
        payload = _build_stop_limit_payload(symbol, side, quantity, price, stop_price)

    else:
        raise ValueError(f"Unsupported order type: '{order_type}'.")

    log.debug("Order payload: %s", payload)
    response = client.place_order(payload)
    log.info("Order placed successfully | orderId=%s | status=%s", response.get("orderId"), response.get("status"))
    return response
