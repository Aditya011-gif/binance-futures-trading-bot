# 🤖 Binance Futures Testnet Trading Bot

A command-line Python application for placing orders on the **Binance Futures Testnet (USDT-M)**. Supports **Market**, **Limit**, and **Stop-Limit** order types with structured logging, input validation, and clean error handling.

---

## 📁 Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package init
│   ├── client.py            # Binance REST API client (HMAC-SHA256 signing)
│   ├── orders.py            # Order building, placement, and response formatting
│   ├── validators.py        # Input validation with clear error messages
│   └── logging_config.py    # Rotating file + console logging setup
├── logs/
│   └── trading_bot.log      # Auto-generated log file
├── cli.py                   # CLI entry point (Click-based)
├── .env.example             # Template for API credentials
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 🚀 Setup

### Prerequisites

- **Python 3.8+** installed
- **Binance Futures Testnet** account with API credentials

### 1. Clone the repository

```bash
git clone <repo-url>
cd trading_bot
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

1. Go to [Binance Futures Testnet](https://testnet.binancefuture.com/) and register/log in.
2. Generate API credentials from the **API Key** section.
3. Copy the example environment file and add your keys:

```bash
cp .env.example .env
```

4. Edit `.env` and replace with your actual keys:

```env
BINANCE_API_KEY=your_actual_api_key
BINANCE_API_SECRET=your_actual_api_secret
```

> ⚠️ **Never commit your `.env` file.** It is included in `.gitignore`.

---

## 📖 Usage

All commands are run from the `trading_bot/` directory.

### Check connectivity

```bash
python cli.py ping
```

### Get current price

```bash
python cli.py price --symbol BTCUSDT
```

### View account balance

```bash
python cli.py account
```

### Place a MARKET order

```bash
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Place a LIMIT order

```bash
python cli.py order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500
```

### Place a STOP-LIMIT order (Bonus)

```bash
python cli.py order --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.001 --price 100000 --stop-price 99500
```

### List open orders

```bash
python cli.py open-orders
python cli.py open-orders --symbol BTCUSDT
```

### Cancel an order

```bash
python cli.py cancel --symbol BTCUSDT --order-id 123456789
```

### Enable verbose logging

Add `-v` before any command to see DEBUG-level output:

```bash
python cli.py -v order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

---

## 📋 CLI Reference

| Command        | Description                          |
|----------------|--------------------------------------|
| `ping`         | Test API connectivity                |
| `price`        | Fetch latest price for a symbol      |
| `account`      | Show testnet account balances        |
| `order`        | Place a new order                    |
| `open-orders`  | List all open/active orders          |
| `cancel`       | Cancel an order by ID                |

### `order` options

| Flag            | Required | Description                                     |
|-----------------|----------|-------------------------------------------------|
| `--symbol, -s`  | ✅       | Trading pair (e.g., `BTCUSDT`)                  |
| `--side`        | ✅       | `BUY` or `SELL`                                 |
| `--type`        | ✅       | `MARKET`, `LIMIT`, or `STOP_LIMIT`              |
| `--quantity, -q`| ✅       | Order quantity                                   |
| `--price, -p`   | LIMIT/STOP_LIMIT | Limit price                            |
| `--stop-price`  | STOP_LIMIT | Trigger/stop price                            |

---

## 📝 Logging

All API requests, responses, and errors are logged to `logs/trading_bot.log` with rotating file handling (max 5 MB, 3 backups).

**Log format:** `timestamp | level | module | message`

Example log entry:
```
2026-05-01 12:00:00 | INFO     | trading_bot.orders  | Placing order...
2026-05-01 12:00:00 | DEBUG    | trading_bot.client  | API Request: POST /fapi/v1/order | params={symbol: BTCUSDT, ...}
2026-05-01 12:00:01 | DEBUG    | trading_bot.client  | API Response: HTTP 200 | body={...}
2026-05-01 12:00:01 | INFO     | trading_bot.orders  | Order placed successfully!
```

---

## 🏗️ Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   CLI Layer  │────▶│ Order Logic  │────▶│  API Client  │
│   (cli.py)   │     │ (orders.py)  │     │ (client.py)  │
└──────┬───────┘     └──────────────┘     └──────┬───────┘
       │                                         │
       ▼                                         ▼
┌──────────────┐                         ┌──────────────┐
│  Validators  │                         │   Binance    │
│(validators.py)                         │   Testnet    │
└──────────────┘                         └──────────────┘
```

- **CLI Layer** (`cli.py`): Handles user input via Click, routes to order logic
- **Validators** (`validators.py`): Validates all inputs before they reach the API
- **Order Logic** (`orders.py`): Builds payloads, formats summaries, invokes the client
- **API Client** (`client.py`): Signs requests (HMAC-SHA256), handles HTTP, parses responses
- **Logging** (`logging_config.py`): Configures file + console logging

---

## ⚠️ Assumptions

1. **Testnet only** — This bot is designed exclusively for `https://testnet.binancefuture.com`. Do not use real API keys.
2. **USDT-M Futures** — All orders target USDT-margined perpetual contracts.
3. **No WebSocket** — This is a REST-only implementation for order placement.
4. **Symbol validation** — The bot validates symbol format (alphanumeric, uppercase) but does not pre-fetch the full list of valid symbols from the exchange. Invalid symbols will be rejected by the API with a clear error message.
5. **Time-in-force** — Defaults to `GTC` (Good-Till-Cancel) for LIMIT and STOP_LIMIT orders.
6. **Python 3.8+** is required.

---

## 🧪 Sample Log Files

Sample logs from successful test runs are included in the `logs/` directory:
- `trading_bot.log` — Contains logs from both MARKET and LIMIT order placements.

---

## 📦 Dependencies

| Package        | Purpose                                  |
|----------------|------------------------------------------|
| `requests`     | HTTP client for Binance REST API         |
| `click`        | CLI framework with argument parsing      |
| `python-dotenv`| Load API keys from `.env` file           |

---

## License

This project is created as an assignment submission. Use at your own risk.
