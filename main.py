"""Entry point for the Binance Futures Testnet trading bot CLI."""

import sys

import requests

from cli import ValidationError, parse_args, validate_args
from client import BinanceAPIError, BinanceFuturesClient
from config import load_config
from logger import get_logger

logger = get_logger(__name__)


def print_order_summary(params, response: dict) -> None:
    """Print a formatted summary of the placed order."""
    print("\n" + "=" * 55)
    print("  ORDER REQUEST SUMMARY")
    print("=" * 55)
    print(f"  Symbol     : {params.symbol}")
    print(f"  Side       : {params.side}")
    print(f"  Type       : {params.order_type}")
    print(f"  Quantity   : {params.quantity}")
    if params.price is not None:
        print(f"  Price      : {params.price}")
    # [ADDED] Display stop price in summary when present
    if params.stop_price is not None:
        print(f"  Stop Price : {params.stop_price}")
    print("-" * 55)
    print("  ORDER RESPONSE")
    print("-" * 55)
    print(f"  Order ID     : {response.get('orderId', 'N/A')}")
    print(f"  Status       : {response.get('status', 'N/A')}")
    print(f"  Executed Qty : {response.get('executedQty', 'N/A')}")
    avg_price = response.get("avgPrice") or response.get("price", "N/A")
    print(f"  Avg Price    : {avg_price}")
    # [ADDED] Show stop price from response when present (returned by Binance for STOP orders)
    if response.get("stopPrice") not in (None, "0", "0.00000000"):
        print(f"  Stop Price   : {response.get('stopPrice')}")
    print("=" * 55)
    print("  ✓ Order placed successfully.")
    print("=" * 55 + "\n")


def main() -> None:
    """Main application entry point."""
    try:
        args = parse_args()
    except SystemExit:
        sys.exit(1)

    try:
        order_params = validate_args(args)
    except ValidationError as exc:
        print(f"\n[Validation Failed]\n{exc}\n")
        logger.error("Validation failed: %s", exc)
        sys.exit(1)

    try:
        config = load_config()
    except EnvironmentError as exc:
        print(f"\n[Configuration Error] {exc}\n")
        logger.error("Configuration error: %s", exc)
        sys.exit(1)

    client = BinanceFuturesClient(config)

    try:
        response = client.place_order(
            symbol=order_params.symbol,
            side=order_params.side,
            order_type=order_params.order_type,
            quantity=order_params.quantity,
            price=order_params.price,
            stop_price=order_params.stop_price,  # [ADDED]
        )
    except BinanceAPIError as exc:
        print(f"\n[API Error] {exc}\n")
        logger.error("Binance API error: code=%s message=%s", exc.code, exc.message)
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        print("\n[Network Error] Could not connect to Binance Testnet. Check your internet connection.\n")
        sys.exit(1)
    except requests.exceptions.Timeout:
        print("\n[Network Error] The request timed out. Please try again.\n")
        sys.exit(1)
    except requests.exceptions.RequestException as exc:
        print(f"\n[Network Error] Unexpected network failure: {exc}\n")
        logger.exception("Unexpected network error")
        sys.exit(1)
    except Exception as exc:
        print(f"\n[Unexpected Error] {exc}\n")
        logger.exception("Unexpected error during order placement")
        sys.exit(1)

    logger.info(
        "Order placed successfully | orderId=%s status=%s",
        response.get("orderId"),
        response.get("status"),
    )
    print_order_summary(order_params, response)


if __name__ == "__main__":
    main()