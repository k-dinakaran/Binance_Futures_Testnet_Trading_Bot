"""Configuration module: loads API credentials and constants from environment variables."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    api_key: str
    secret_key: str
    base_url: str = "https://testnet.binancefuture.com"
    recv_window: int = 5000


def load_config() -> Config:
    """Load and validate configuration from environment variables."""
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    secret_key = os.getenv("BINANCE_SECRET_KEY", "").strip()

    if not api_key:
        raise EnvironmentError("BINANCE_API_KEY environment variable is not set.")
    if not secret_key:
        raise EnvironmentError("BINANCE_SECRET_KEY environment variable is not set.")

    return Config(api_key=api_key, secret_key=secret_key)