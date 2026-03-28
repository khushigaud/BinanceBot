"""
validators.py
=============
Input validation functions for trading bot CLI arguments.
All validators raise ValueError with descriptive messages on failure.
"""

import re
from typing import Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}

# Binance symbol pattern: 1-20 uppercase letters/digits (e.g. BTCUSDT, ETHUSDT)
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{2,20}$")


# ---------------------------------------------------------------------------
# Individual validators
# ---------------------------------------------------------------------------

def validate_symbol(symbol: str) -> str:
    """
    Validate and normalise a Binance trading symbol.

    Args:
        symbol: Raw symbol string from CLI (case-insensitive).

    Returns:
        Upper-cased, stripped symbol string.

    Raises:
        ValueError: If the symbol format is invalid.
    """
    if not symbol or not isinstance(symbol, str):
        raise ValueError("Symbol must be a non-empty string (e.g. BTCUSDT).")
    normalised = symbol.strip().upper()
    if not _SYMBOL_RE.match(normalised):
        raise ValueError(
            f"Invalid symbol '{symbol}'. "
            "Must be 2–20 uppercase letters/digits with no spaces (e.g. BTCUSDT)."
        )
    return normalised


def validate_side(side: str) -> str:
    """
    Validate the order side.

    Args:
        side: 'BUY' or 'SELL' (case-insensitive).

    Returns:
        Upper-cased side string.

    Raises:
        ValueError: If side is not BUY or SELL.
    """
    if not side or not isinstance(side, str):
        raise ValueError("Side must be a non-empty string.")
    normalised = side.strip().upper()
    if normalised not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Allowed values: {', '.join(sorted(VALID_SIDES))}."
        )
    return normalised


def validate_order_type(order_type: str) -> str:
    """
    Validate the order type.

    Args:
        order_type: 'MARKET', 'LIMIT', or 'STOP_LIMIT' (case-insensitive).

    Returns:
        Upper-cased order type string.

    Raises:
        ValueError: If the type is not recognised.
    """
    if not order_type or not isinstance(order_type, str):
        raise ValueError("Order type must be a non-empty string.")
    normalised = order_type.strip().upper()
    if normalised not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Allowed values: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return normalised


def validate_quantity(quantity: float) -> float:
    """
    Validate the order quantity.

    Args:
        quantity: Numeric quantity of the asset to trade.

    Returns:
        The validated quantity as a float.

    Raises:
        ValueError: If quantity is not a positive number.
    """
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity must be a numeric value, got '{quantity}'.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than 0, got {qty}.")
    return qty


def validate_price(price: Optional[float], order_type: str) -> Optional[float]:
    """
    Validate the limit price, enforcing its presence for LIMIT / STOP_LIMIT orders.

    Args:
        price:      Numeric price value or None.
        order_type: Already-validated order type string.

    Returns:
        The validated price as a float, or None for MARKET orders.

    Raises:
        ValueError: If price is missing for a LIMIT/STOP_LIMIT order,
                    or if the provided price is non-positive.
    """
    order_type = order_type.upper()
    if order_type in ("LIMIT", "STOP_LIMIT"):
        if price is None:
            raise ValueError(
                f"--price is required for {order_type} orders."
            )
        try:
            p = float(price)
        except (TypeError, ValueError):
            raise ValueError(f"Price must be a numeric value, got '{price}'.")
        if p <= 0:
            raise ValueError(f"Price must be greater than 0, got {p}.")
        return p
    # MARKET orders: ignore any price that was accidentally passed
    return None


def validate_stop_price(stop_price: Optional[float], order_type: str) -> Optional[float]:
    """
    Validate the stop-trigger price for STOP_LIMIT orders.

    Args:
        stop_price: Numeric stop price or None.
        order_type: Already-validated order type string.

    Returns:
        The validated stop price as a float, or None.

    Raises:
        ValueError: If stop_price is missing or non-positive for STOP_LIMIT orders.
    """
    if order_type.upper() == "STOP_LIMIT":
        if stop_price is None:
            raise ValueError("--stop-price is required for STOP_LIMIT orders.")
        try:
            sp = float(stop_price)
        except (TypeError, ValueError):
            raise ValueError(f"Stop price must be a numeric value, got '{stop_price}'.")
        if sp <= 0:
            raise ValueError(f"Stop price must be greater than 0, got {sp}.")
        return sp
    return None


# ---------------------------------------------------------------------------
# Aggregate validator (convenience)
# ---------------------------------------------------------------------------

def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> dict:
    """
    Run all validators and return a clean, normalised parameter dict.

    Args:
        symbol:     Trading pair symbol.
        side:       BUY or SELL.
        order_type: MARKET, LIMIT, or STOP_LIMIT.
        quantity:   Trade quantity.
        price:      Limit price (required for LIMIT / STOP_LIMIT).
        stop_price: Stop-trigger price (required for STOP_LIMIT).

    Returns:
        Dict with validated and normalised values.

    Raises:
        ValueError: On the first validation failure encountered.
    """
    v_symbol     = validate_symbol(symbol)
    v_side       = validate_side(side)
    v_type       = validate_order_type(order_type)
    v_qty        = validate_quantity(quantity)
    v_price      = validate_price(price, v_type)
    v_stop_price = validate_stop_price(stop_price, v_type)

    return {
        "symbol":     v_symbol,
        "side":       v_side,
        "order_type": v_type,
        "quantity":   v_qty,
        "price":      v_price,
        "stop_price": v_stop_price,
    }
