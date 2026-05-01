"""
Order placement logic for the trading bot.

Translates validated OrderParams into Binance API calls and
formats the response for display and logging.
"""

import logging
from typing import Any, Dict

from .client import BinanceClient, BinanceAPIError
from .validators import OrderParams

logger = logging.getLogger("trading_bot.orders")


def _build_order_payload(params: OrderParams) -> Dict[str, Any]:
    """
    Convert validated OrderParams into the API payload dictionary.

    Handles mapping of internal order types (e.g., STOP_LIMIT) to
    Binance API types (STOP) with the correct additional fields.
    """
    payload: Dict[str, Any] = {
        "symbol": params.symbol,
        "side": params.side,
        "quantity": params.quantity,
    }

    if params.order_type == "MARKET":
        payload["type"] = "MARKET"

    elif params.order_type == "LIMIT":
        payload["type"] = "LIMIT"
        payload["price"] = params.price
        payload["timeInForce"] = params.time_in_force

    elif params.order_type == "STOP_LIMIT":
        # Binance Futures uses type=STOP for stop-limit orders
        payload["type"] = "STOP"
        payload["price"] = params.price
        payload["stopPrice"] = params.stop_price
        payload["timeInForce"] = params.time_in_force

    logger.debug("Built order payload: %s", payload)
    return payload


def format_order_summary(params: OrderParams) -> str:
    """Create a human-readable summary of the order request."""
    lines = [
        "╔══════════════════════════════════════════╗",
        "║          ORDER REQUEST SUMMARY            ║",
        "╠══════════════════════════════════════════╣",
        f"  Symbol      : {params.symbol}",
        f"  Side        : {params.side}",
        f"  Type        : {params.order_type}",
        f"  Quantity    : {params.quantity}",
    ]

    if params.price is not None:
        lines.append(f"  Price       : {params.price}")
    if params.stop_price is not None:
        lines.append(f"  Stop Price  : {params.stop_price}")

    lines.append("╚══════════════════════════════════════════╝")
    return "\n".join(lines)


def format_order_response(response: Dict[str, Any]) -> str:
    """Create a human-readable summary of the API response."""
    lines = [
        "╔══════════════════════════════════════════╗",
        "║          ORDER RESPONSE DETAILS           ║",
        "╠══════════════════════════════════════════╣",
        f"  Order ID    : {response.get('orderId', 'N/A')}",
        f"  Symbol      : {response.get('symbol', 'N/A')}",
        f"  Side        : {response.get('side', 'N/A')}",
        f"  Type        : {response.get('type', 'N/A')}",
        f"  Status      : {response.get('status', 'N/A')}",
        f"  Quantity    : {response.get('origQty', 'N/A')}",
        f"  Executed Qty: {response.get('executedQty', 'N/A')}",
        f"  Avg Price   : {response.get('avgPrice', 'N/A')}",
        f"  Price       : {response.get('price', 'N/A')}",
    ]

    if response.get("stopPrice"):
        lines.append(f"  Stop Price  : {response.get('stopPrice')}")

    lines.append(f"  Time        : {response.get('updateTime', 'N/A')}")
    lines.append("╚══════════════════════════════════════════╝")
    return "\n".join(lines)


def place_order(client: BinanceClient, params: OrderParams) -> Dict[str, Any]:
    """
    Place an order on Binance Futures Testnet.

    Args:
        client: Authenticated BinanceClient instance.
        params: Validated OrderParams.

    Returns:
        Order response dictionary from the API.

    Raises:
        BinanceAPIError: If the API rejects the order.
    """
    # Log the request (compact, no box formatting — CLI handles display)
    logger.info(
        "Placing order: %s %s %s qty=%s price=%s stop=%s",
        params.order_type, params.side, params.symbol,
        params.quantity, params.price, params.stop_price,
    )

    # Build and send the order
    payload = _build_order_payload(params)
    response = client.place_order(**payload)

    # Log key response fields
    logger.info(
        "Order placed successfully: orderId=%s symbol=%s status=%s "
        "executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("symbol"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )

    return response

