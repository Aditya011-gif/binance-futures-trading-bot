"""
Binance Futures Testnet API client.

Handles authentication (HMAC-SHA256 signing), request construction,
and low-level communication with the Binance Futures Testnet REST API.
"""

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

# Binance Futures Testnet base URL
BASE_URL = "https://testnet.binancefuture.com"

# Timeout for all HTTP requests (seconds)
REQUEST_TIMEOUT = 15


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, status_code: int, code: int, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error {code}: {message} (HTTP {status_code})")


class BinanceClient:
    """
    Lightweight wrapper around the Binance Futures Testnet REST API.

    Handles:
        - HMAC-SHA256 request signing
        - Timestamp synchronization
        - Structured error handling
        - Request/response logging
    """

    def __init__(self, api_key: str, api_secret: str):
        """
        Initialize the Binance client.

        Args:
            api_key: Binance Futures Testnet API key.
            api_secret: Binance Futures Testnet API secret.
        """
        if not api_key or not api_secret:
            raise ValueError("API key and secret must be provided. Check your .env file.")

        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = BASE_URL

        self.session = requests.Session()
        self.session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        })

        logger.info("BinanceClient initialized (testnet: %s)", self.base_url)

    def _generate_signature(self, query_string: str) -> str:
        """Create HMAC-SHA256 signature for a query string."""
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return signature

    def _get_timestamp(self) -> int:
        """Return current timestamp in milliseconds."""
        return int(time.time() * 1000)

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        """
        Send an HTTP request to the Binance API.

        Args:
            method: HTTP method (GET, POST, DELETE).
            endpoint: API endpoint path (e.g., /fapi/v1/order).
            params: Query/body parameters.
            signed: Whether this request requires HMAC signing.

        Returns:
            Parsed JSON response as a dictionary.

        Raises:
            BinanceAPIError: If the API returns an error.
            requests.RequestException: On network-level failures.
        """
        url = f"{self.base_url}{endpoint}"
        params = params or {}

        if signed:
            params["timestamp"] = self._get_timestamp()
            params["recvWindow"] = 5000
            query_string = urlencode(params)
            params["signature"] = self._generate_signature(query_string)

        logger.debug(
            "API Request: %s %s | params=%s",
            method.upper(),
            endpoint,
            {k: v for k, v in params.items() if k != "signature"},
        )

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params if method.upper() == "GET" else None,
                data=params if method.upper() != "GET" else None,
                timeout=REQUEST_TIMEOUT,
            )

            logger.debug(
                "API Response: HTTP %d | body=%s",
                response.status_code,
                response.text[:500],
            )

            # Parse response
            data = response.json()

            # Check for API-level errors
            if response.status_code >= 400:
                error_code = data.get("code", -1)
                error_msg = data.get("msg", "Unknown error")
                logger.error(
                    "API error: code=%d, msg=%s, http=%d",
                    error_code,
                    error_msg,
                    response.status_code,
                )
                raise BinanceAPIError(response.status_code, error_code, error_msg)

            return data

        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s %s", method, endpoint)
            raise
        except requests.exceptions.ConnectionError:
            logger.error("Connection failed: %s %s", method, endpoint)
            raise
        except requests.exceptions.RequestException as e:
            logger.error("Request failed: %s", str(e))
            raise

    # ── Public API Methods ──────────────────────────────────────────────

    def get_server_time(self) -> Dict[str, Any]:
        """Fetch Binance server time (useful for connectivity check)."""
        return self._request("GET", "/fapi/v1/time")

    def get_exchange_info(self) -> Dict[str, Any]:
        """Fetch exchange trading rules and symbol information."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_ticker_price(self, symbol: str) -> Dict[str, Any]:
        """Fetch latest price for a symbol."""
        return self._request("GET", "/fapi/v1/ticker/price", params={"symbol": symbol})

    def get_account_info(self) -> Dict[str, Any]:
        """Fetch futures account information (requires signature)."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **params) -> Dict[str, Any]:
        """
        Place a new order on Binance Futures Testnet.

        Args:
            **params: Order parameters (symbol, side, type, quantity, price, etc.)

        Returns:
            Order response dictionary from Binance.
        """
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Query a specific order by ID."""
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an active order."""
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Fetch all open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params, signed=True)

    def ping(self) -> bool:
        """Test connectivity to the Binance API."""
        try:
            self._request("GET", "/fapi/v1/ping")
            logger.info("Ping successful — API is reachable.")
            return True
        except Exception as e:
            logger.error("Ping failed: %s", str(e))
            return False
