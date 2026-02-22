"""CLI argument parsing and input validation module."""

import argparse
from dataclasses import dataclass
from typing import Optional

from logger import get_logger

logger = get_logger(__name__)

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


@dataclass(frozen=True)
class OrderParams:
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float]
    stop_price: Optional[float] = None  # [ADDED] Trigger price for STOP_LIMIT orders


class ValidationError(Exception):
    """Raised when CLI input fails validation."""


def parse_args() -> argparse.Namespace:
    """Define and parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Binance Futures Testnet order placement CLI",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("--symbol", required=True, help="Trading pair symbol (e.g., BTCUSDT)")
    parser.add_argument("--side", required=True, help="Order side: BUY or SELL")
    parser.add_argument("--type", dest="order_type", required=True, help="Order type: MARKET, LIMIT, or STOP_LIMIT")
    parser.add_argument("--quantity", required=True, type=float, help="Order quantity (positive float)")
    parser.add_argument("--price", required=False, type=float, default=None, help="Limit price (required for LIMIT and STOP_LIMIT orders)")
    # [ADDED] New argument for stop-limit trigger price
    parser.add_argument("--stop-price", dest="stop_price", required=False, type=float, default=None, help="Trigger price (required for STOP_LIMIT orders)")
    return parser.parse_args()


def _validate_price_field(errors: list[str], price: Optional[float], flag: str, order_type: str) -> None:
    """[ADDED] Reusable helper: assert a price field is present and positive for a given order type."""
    if price is None:
        errors.append(f"{flag} is required for {order_type} orders.")
    elif price <= 0:
        errors.append(f"{flag} must be a positive number, got {price}.")


def validate_args(args: argparse.Namespace) -> OrderParams:
    """Validate parsed CLI arguments and return a typed OrderParams object."""
    errors: list[str] = []

    symbol = args.symbol.strip().upper()
    if not symbol:
        errors.append("--symbol must not be empty.")

    side = args.side.strip().upper()
    if side not in VALID_SIDES:
        errors.append(f"--side must be one of {sorted(VALID_SIDES)}, got '{args.side}'.")

    order_type = args.order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        errors.append(f"--type must be one of {sorted(VALID_ORDER_TYPES)}, got '{args.order_type}'.")

    if args.quantity <= 0:
        errors.append(f"--quantity must be a positive number, got {args.quantity}.")

    price: Optional[float] = args.price
    stop_price: Optional[float] = args.stop_price  # [ADDED]

    if order_type == "LIMIT":
        _validate_price_field(errors, price, "--price", "LIMIT")

    # [ADDED] STOP_LIMIT requires both --price (limit price) and --stop-price (trigger price)
    if order_type == "STOP_LIMIT":
        _validate_price_field(errors, price, "--price", "STOP_LIMIT")
        _validate_price_field(errors, stop_price, "--stop-price", "STOP_LIMIT")

    if errors:
        for msg in errors:
            logger.warning("Validation error: %s", msg)
        raise ValidationError("\n".join(f"  ✗ {e}" for e in errors))

    return OrderParams(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=args.quantity,
        price=price,
        stop_price=stop_price,  # [ADDED]
    )