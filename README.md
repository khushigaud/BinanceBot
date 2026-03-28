# 🤖 Binance Futures Testnet Trading Bot

A production-ready Python CLI application for placing **USDT-M Futures** orders on the **Binance Testnet**. Built with clean architecture, modular code, structured logging, robust validation, and an interactive prompt mode.

---

## 📁 Project Structure

```
trading_bot/
│
├── bot/
│   ├── __init__.py          # Package metadata
│   ├── client.py            # BinanceFuturesClient — HMAC-SHA256 signed requests
│   ├── orders.py            # Order payload builders + create_order()
│   ├── validators.py        # Input validation functions
│   ├── logging_config.py    # Rotating file + console logging
│   └── cli.py               # argparse CLI + interactive prompt mode
│
├── logs/
│   └── bot.log              # Rotating log file (auto-created)
│
├── cli.py                   # Top-level entry point
├── requirements.txt
├── .env                     # API credentials (never commit this!)
└── README.md
```

---

## ✨ Features

| Feature | Details |
|---|---|
| Order Types | `MARKET`, `LIMIT`, `STOP_LIMIT` (bonus) |
| Sides | `BUY`, `SELL` |
| Authentication | HMAC-SHA256 signed requests |
| Validation | Full input validation with clear error messages |
| Logging | Rotating log file (`logs/bot.log`) + console |
| Error Handling | API errors, network failures, missing credentials |
| Interactive Mode | Step-by-step CLI prompts (`--interactive`) |
| Retry Logic | Automatic retries on 429/5xx responses |

---

## 🔑 Getting Binance Testnet API Keys

1. Visit **[https://testnet.binancefuture.com](https://testnet.binancefuture.com)**
2. Click **"Log In"** and authenticate with your **GitHub account**
3. Click **"API Key"** in the top navigation bar
4. Copy your **API Key** and **Secret Key**
5. Paste them into the `.env` file (see Setup below)

> ⚠️ Testnet keys are completely separate from live Binance keys.

---

## 🛠️ Setup & Installation

### 1. Clone / download the project

```bash
cd trading_bot
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate       # macOS / Linux
venv\Scripts\activate          # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

Edit the `.env` file in the project root:

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_SECRET_KEY=your_testnet_secret_key_here
```

---

## 🚀 Usage

All commands are run from the `trading_bot/` directory.

### MARKET Order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### LIMIT Order

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000
```

### STOP_LIMIT Order (Bonus Feature)

Place a sell order that triggers when price hits 65 000, executing at 64 500:

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \
              --quantity 0.01 --price 64500 --stop-price 65000
```

### Interactive Mode (Bonus Feature)

Step-by-step guided order entry — no flags needed:

```bash
python cli.py --interactive
```

### Debug Logging

```bash
python cli.py --symbol ETHUSDT --side BUY --type MARKET --quantity 0.5 --log-level DEBUG
```

### Help

```bash
python cli.py --help
```

---

## 📊 Sample Output

### Successful MARKET Order

```
========================================
  ORDER SUMMARY
========================================
  Symbol   :  BTCUSDT
  Side     :  BUY
  Type     :  MARKET
  Quantity :  0.01

========================================
  RESPONSE
========================================
  Order ID     :  4751368291
  Status       :  FILLED
  Executed Qty :  0.01
  Avg Price    :  64213.50

  ✅  Order executed successfully
```

### Successful LIMIT Order

```
========================================
  ORDER SUMMARY
========================================
  Symbol   :  BTCUSDT
  Side     :  SELL
  Type     :  LIMIT
  Quantity :  0.01
  Price    :  65000.0

========================================
  RESPONSE
========================================
  Order ID     :  4751399012
  Status       :  NEW
  Executed Qty :  0
  Avg Price    :  65000

  ✅  Order executed successfully
```

### Validation Error

```
  ❌  Error: --price is required for LIMIT orders.
```

### API Error

```
  ❌  Error: Binance API error — Margin is insufficient.  (code -2019, HTTP 400)
```

---

## 📋 CLI Reference

| Flag | Short | Type | Description |
|---|---|---|---|
| `--symbol` | `-s` | str | Trading pair (e.g. `BTCUSDT`) |
| `--side` | | str | `BUY` or `SELL` |
| `--type` | `-t` | str | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | `-q` | float | Asset quantity (> 0) |
| `--price` | `-p` | float | Limit price (LIMIT / STOP_LIMIT only) |
| `--stop-price` | | float | Stop trigger price (STOP_LIMIT only) |
| `--interactive` | `-i` | flag | Launch interactive prompt mode |
| `--log-level` | | str | `DEBUG` \| `INFO` \| `WARNING` \| `ERROR` |

---

## 🪵 Logging

Logs are written to `logs/bot.log` with automatic rotation (5 MB / 3 backups).

Each entry includes: `timestamp | level | module | message`

```
2025-01-15 09:00:01 | INFO     | trading_bot.client | POST /fapi/v1/order | params: {...}
2025-01-15 09:00:01 | INFO     | trading_bot.orders | Order placed successfully | orderId=4751368291
```

---

## ⚙️ Architecture Notes

- **`client.py`** — All HTTP communication is isolated here. Signing, retries, and error parsing happen in one place.
- **`orders.py`** — Pure payload-builder functions (easily unit-testable) plus `create_order()` orchestrator.
- **`validators.py`** — All validation is independent of the CLI, making it reusable in any context.
- **`logging_config.py`** — Single call to `setup_logging()` configures the entire `trading_bot.*` logger hierarchy.
- **`cli.py`** — Thin orchestration layer: parse → validate → client → order → print.

---

## 🔒 Security

- Never commit your `.env` file. Add it to `.gitignore`.
- Testnet keys cannot access real funds.
- API keys are never logged — only sanitised parameter dicts appear in logs.

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP client with connection pooling |
| `python-dotenv` | Load `.env` credentials |
| `urllib3` | Retry adapter for requests |
| `typer` | Optional: enhanced CLI (available for extension) |

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

*(Add your test files to a `tests/` directory using `pytest` + `responses` for HTTP mocking.)*
