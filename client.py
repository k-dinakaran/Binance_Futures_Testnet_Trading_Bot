"""Binance Futures Testnet API client module."""

import hashlib
import hmac
import time
from typing import Any, Optional
from urllib.parse import urlencode

import requests

from config import Config
from logger import get_logger

logger = get_logger(__name__)


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceFuturesClient:
    """Client for interacting with the Binance USDT-M Futures Testnet REST API."""

    ORDER_ENDPOINT = "/fapi/v1/order"

    def __init__(self, config: Config) -> None:
        self._api_key = config.api_key
        self._secret_key = config.secret_key
        self._base_url = config.base_url.rstrip("/")
        self._recv_window = config.recv_window
        self._session = requests.Session()
        self._session.headers.update({
            "X-MBX-APIKEY": self._api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        })

    def _sign(self, params: dict[str, Any]) -> str:
        """Generate HMAC-SHA256 signature for the given parameter dict."""
        query_string = urlencode(params)
        return hmac.new(
            self._secret_key.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _build_signed_params(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Attach timestamp, recvWindow, and signature to payload."""
        payload["timestamp"] = int(time.time() * 1000)
        payload["recvWindow"] = self._recv_window
        payload["signature"] = self._sign(payload)
        return payload

    def _build_payload(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float],
        stop_price: Optional[float],
    ) -> dict[str, Any]:
        """
        Construct the order payload dict for the given order type.

        STOP_LIMIT maps to Binance Futures API type 'STOP' (stop-limit).
        STOP_MARKET would be the market-fill variant and is intentionally unsupported here.
        """
        api_type = "STOP" if order_type == "STOP_LIMIT" else order_type

        payload: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": api_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            payload["price"] = price
            payload["timeInForce"] = "GTC"

        if order_type == "STOP_LIMIT":
            payload["price"] = price            # Limit fill price
            payload["stopPrice"] = stop_price   # Trigger price that activates the order
            payload["timeInForce"] = "GTC"

        return payload

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
    ) -> dict[str, Any]:
        """
        Place a MARKET, LIMIT, or STOP_LIMIT order on Binance Futures Testnet.

        Args:
            symbol: Trading pair (e.g., BTCUSDT).
            side: BUY or SELL.
            order_type: MARKET, LIMIT, or STOP_LIMIT.
            quantity: Order quantity.
            price: Limit price; required for LIMIT and STOP_LIMIT.
            stop_price: Trigger price; required for STOP_LIMIT.

        Returns:
            Parsed JSON response dict from Binance.

        Raises:
            BinanceAPIError: On API-level errors.
            requests.RequestException: On network-level failures.
        """
        payload = self._build_payload(symbol, side, order_type, quantity, price, stop_price)
        signed_payload = self._build_signed_params(payload)

        log_payload = {k: v for k, v in signed_payload.items() if k != "signature"}
        logger.info("Placing order | payload: %s", log_payload)

        url = f"{self._base_url}{self.ORDER_ENDPOINT}"

        try:
            response = self._session.post(url, data=signed_payload, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected request error: %s", exc)
            raise

        logger.info("API response | status_code=%s body=%s", response.status_code, response.text)

        try:
            data: dict[str, Any] = response.json()
        except ValueError as exc:
            logger.error("Failed to decode API response as JSON: %s | raw=%s", exc, response.text)
            raise

        if "code" in data and data["code"] != 200:
            raise BinanceAPIError(code=data["code"], message=data.get("msg", "Unknown error"))

        if not response.ok:
            raise BinanceAPIError(code=response.status_code, message=response.text)

        return data