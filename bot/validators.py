"""
Input validation for trading bot parameters.

Validates symbol format, side, order type, quantity, price,
and stop-price before requests are sent to the Binance API.
"""

import logging
import re
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger("trading_bot.validators")

# Common USDT-M futures symbols (non-exhaustive; the API itself enforces valid symbols)
VALID_SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{2,20}$")
VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


@dataclass
class OrderParams:
    """Validated order parameters."""
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: str = "GTC"


class ValidationError(Exception):
    """Raised when user input fails validation."""
    pass


def validate_symbol(symbol: str) -> str:
    """Validate and normalize the trading symbol."""
    symbol = symbol.strip().upper()
    if not VALID_SYMBOL_PATTERN.match(symbol):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Must be 2-20 uppercase alphanumeric characters (e.g., BTCUSDT)."
        )
    logger.debug("Symbol validated: %s", symbol)
    return symbol


def validate_side(side: str) -> str:
    """Validate the order side (BUY or SELL)."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    logger.debug("Side validated: %s", side)
    return side


def validate_order_type(order_type: str) -> str:
    """Validate the order type."""
    order_type = order_type.strip().upper().replace("-", "_")
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    logger.debug("Order type validated: %s", order_type)
    return order_type


def validate_quantity(quantity: float) -> float:
    """Validate the order quantity."""
    if quantity <= 0:
        raise ValidationError(f"Quantity must be a positive number, got {quantity}.")
    logger.debug("Quantity validated: %s", quantity)
    return quantity


def validate_price(price: Optional[float], order_type: str) -> Optional[float]:
    """Validate price — required for LIMIT and STOP_LIMIT orders."""
    if order_type in ("LIMIT", "STOP_LIMIT"):
        if price is None or price <= 0:
            raise ValidationError(
                f"Price is required and must be positive for {order_type} orders."
            )
    logger.debug("Price validated: %s", price)
    return price


def validate_stop_price(stop_price: Optional[float], order_type: str) -> Optional[float]:
    """Validate stop price — required for STOP_LIMIT orders."""
    if order_type == "STOP_LIMIT":
        if stop_price is None or stop_price <= 0:
            raise ValidationError(
                "Stop price is required and must be positive for STOP_LIMIT orders."
            )
    logger.debug("Stop price validated: %s", stop_price)
    return stop_price


def validate_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> OrderParams:
    """
    Run all validations and return a clean OrderParams object.

    Raises:
        ValidationError: If any parameter is invalid.
    """
    logger.info("Validating order parameters...")

    v_symbol = validate_symbol(symbol)
    v_side = validate_side(side)
    v_order_type = validate_order_type(order_type)
    v_quantity = validate_quantity(quantity)
    v_price = validate_price(price, v_order_type)
    v_stop_price = validate_stop_price(stop_price, v_order_type)

    params = OrderParams(
        symbol=v_symbol,
        side=v_side,
        order_type=v_order_type,
        quantity=v_quantity,
        price=v_price,
        stop_price=v_stop_price,
    )

    logger.info("All parameters validated successfully.")
    return params
