# Binance Futures Testnet Trading Bot

A CLI-based Python application for placing orders on the Binance USDT-M Futures Testnet. Built with a clean, modular architecture and production-level engineering practices.

---

## Project Overview

This bot connects to the [Binance Futures Testnet](https://testnet.binancefuture.com) via direct REST API calls and allows users to place MARKET, LIMIT, and STOP-LIMIT orders from the command line. API credentials are loaded from environment variables, all activity is logged to file, and errors are handled gracefully at every layer.

---

## Features

- Place MARKET, LIMIT, and STOP-LIMIT orders
- Supports both BUY and SELL sides
- Full CLI interface via `argparse`
- Input validation with descriptive error messages
- Structured logging to `logs/bot.log`
- HMAC-SHA256 request signing
- Clean exception handling for API errors, network failures, and invalid input
- No hardcoded credentials — environment variable driven

---

## Architecture Overview

The project follows strict separation of concerns across five modules:

| Module | Responsibility |
|---|---|
| `main.py` | Entry point; orchestrates config, CLI, and client layers |
| `cli.py` | Argument parsing and input validation; returns a typed `OrderParams` object |
| `client.py` | Binance REST API interaction; handles signing, HTTP requests, and response parsing |
| `config.py` | Loads and validates API credentials from environment variables |
| `logger.py` | Configures a rotating file logger used across all modules |

No Binance logic lives in the CLI layer. No CLI logic lives in the client layer. Each module can be tested and modified independently.

---

## Project Structure

```
trading_bot/
│
├── logs/
│   └── bot.log
│
├── cli.py
├── client.py
├── config.py
├── logger.py
├── main.py
├── requirements.txt
├── .env.example
└── README.md
```

---

## Setup Instructions

**1. Clone the repository**

```bash
git clone https://github.com/your-username/trading-bot.git
cd trading-bot
```

**2. Create and activate a virtual environment**

```bash
python3 -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Create your `.env` file**

```bash
cp .env.example .env
```

Open `.env` and replace the placeholder values with your Binance Futures Testnet API credentials.

---

## Environment Variables

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_SECRET_KEY=your_testnet_secret_key_here
```

Testnet API keys can be generated at [testnet.binancefuture.com](https://testnet.binancefuture.com). These credentials are never committed to source control.

---

## How to Run

**MARKET order**

```bash
python main.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

**LIMIT order**

```bash
python main.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
```

**STOP-LIMIT order**

```bash
python main.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 --price 64000 --stop-price 64500
```

**CLI argument reference**

| Argument | Required | Description |
|---|---|---|
| `--symbol` | Always | Trading pair (e.g., `BTCUSDT`) |
| `--side` | Always | `BUY` or `SELL` |
| `--type` | Always | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | Always | Positive float |
| `--price` | LIMIT, STOP_LIMIT | Limit fill price |
| `--stop-price` | STOP_LIMIT | Trigger price that activates the order |

**Example success output**

```
=======================================================
  ORDER REQUEST SUMMARY
=======================================================
  Symbol     : BTCUSDT
  Side       : SELL
  Type       : STOP_LIMIT
  Quantity   : 0.01
  Price      : 64000.0
  Stop Price : 64500.0
-------------------------------------------------------
  ORDER RESPONSE
-------------------------------------------------------
  Order ID     : 3951265789
  Status       : NEW
  Executed Qty : 0
  Avg Price    : 0
  Stop Price   : 64500.0
=======================================================
  ✓ Order placed successfully.
=======================================================
```

---

## Logging

All activity is written to `logs/bot.log` using a rotating file handler (5 MB max, 3 backups). The console only surfaces `WARNING` and above to keep output clean.

Each log entry captures:

- Full request payload (excluding signature)
- Raw API response with HTTP status code
- Validation errors with field context
- Network exceptions and unexpected errors

Log format:

```
2024-01-15 14:32:01 | INFO     | client | Placing order | payload: {'symbol': 'BTCUSDT', ...}
2024-01-15 14:32:02 | INFO     | client | API response | status_code=200 body={"orderId": 3951265789, ...}
```

---

## Assumptions

- The Binance Futures Testnet API behaves consistently with the production Futures API for order placement endpoints.
- `STOP_LIMIT` maps to Binance Futures API type `STOP` (stop-limit, not `STOP_MARKET`). The `stopPrice` field triggers the order; `price` sets the limit fill price.
- `timeInForce` is set to `GTC` (Good Till Cancelled) for all LIMIT and STOP-LIMIT orders.
- The testnet environment may have intermittent availability; network errors are handled and logged accordingly.
- Quantity and price precision must comply with Binance symbol filters for the order to be accepted. No automatic rounding is applied.

---

## Evaluation Criteria Mapping

| Requirement | Implementation |
|---|---|
| Modular architecture | Five single-responsibility modules; no cross-layer logic leakage |
| Input validation | `cli.py` — validates all fields before any API call is made |
| API interaction | `client.py` — handles signing, HTTP, and error parsing independently |
| Logging | `logger.py` — rotating file logger; request, response, and error logging throughout |
| Exception handling | Distinct handling for `BinanceAPIError`, `ConnectionError`, `Timeout`, and `ValidationError` |
| Environment variables | `config.py` with `python-dotenv`; raises `EnvironmentError` if keys are missing |
| STOP-LIMIT support | Full implementation with `--stop-price` argument and correct Binance API mapping |
| Clean exit codes | `sys.exit(1)` on all failure paths; `0` on success |

---

## Future Improvements

- **Symbol filter validation** — query `/fapi/v1/exchangeInfo` to validate quantity/price precision before placing an order, rather than letting Binance reject it.
- **Order status polling** — after placement, poll the order status endpoint until the order reaches a terminal state (`FILLED`, `CANCELLED`).
- **Configuration file support** — allow default symbol, quantity, and side to be specified in a `config.yaml` for repeated use.
- **Position and balance checks** — query account balance before order submission to surface funding issues early.
- **Unit and integration tests** — mock the Binance API responses with `responses` or `pytest-httpx` to enable reliable CI testing.
- **Support for additional order types** — `TAKE_PROFIT`, `TAKE_PROFIT_MARKET`, and `TRAILING_STOP_MARKET` follow naturally from the existing architecture.