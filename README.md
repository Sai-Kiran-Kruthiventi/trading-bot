# Binance Futures Testnet Trading Bot

A clean, production-style Python CLI for placing orders on the **Binance Futures Testnet (USDT-M)**.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package marker
│   ├── client.py            # Binance REST API wrapper (signed requests, error handling)
│   ├── orders.py            # Order placement logic + OrderResult dataclass
│   ├── validators.py        # Input validation for all order parameters
│   └── logging_config.py   # Dual-sink logger (file + console)
├── cli.py                   # CLI entry point (argparse)
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Register a Binance Futures Testnet account

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Sign up / log in with a GitHub account
3. Navigate to **API Key** and generate a key pair
4. Copy your **API Key** and **Secret Key**

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Export credentials

```bash
export BINANCE_API_KEY=your_api_key_here
export BINANCE_API_SECRET=your_secret_key_here
```

---

## Usage

### Place a MARKET order

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.01
```

### Place a LIMIT order

```bash
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.01 --price 95000
```

### Place a STOP_MARKET order (bonus order type)

```bash
python cli.py place --symbol ETHUSDT --side BUY --type STOP_MARKET --qty 0.1 --stop-price 3000
```

### Place a reduce-only order

```bash
python cli.py place --symbol BTCUSDT --side SELL --type MARKET --qty 0.01 --reduce-only
```

### View account info

```bash
python cli.py account
```

### List open orders

```bash
python cli.py orders
python cli.py orders --symbol BTCUSDT
```

---

## CLI Reference

```
usage: trading_bot place --symbol SYMBOL --side {BUY,SELL} --type {MARKET,LIMIT,STOP_MARKET}
                         --qty QTY [--price PRICE] [--stop-price STOP_PRICE]
                         [--tif {GTC,IOC,FOK,GTX}] [--reduce-only]
```

| Flag | Required | Description |
|---|---|---|
| `--symbol` | ✅ | Trading pair (e.g. `BTCUSDT`) |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` | ✅ | `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `--qty` | ✅ | Order quantity |
| `--price` | LIMIT only | Limit price |
| `--stop-price` | STOP_MARKET only | Stop trigger price |
| `--tif` | optional | Time-in-force: `GTC` (default), `IOC`, `FOK`, `GTX` |
| `--reduce-only` | optional | Mark as reduce-only |

---

## Logging

Logs are written to `logs/trading_YYYYMMDD.log` at DEBUG level and to the console at INFO level.

Each log entry includes timestamp, level, logger name, and message:

```
2025-01-15 14:23:01 | INFO     | trading_bot.cli     | Order request | symbol=BTCUSDT ...
2025-01-15 14:23:02 | INFO     | trading_bot.client  | Placing BUY MARKET order | symbol=BTCUSDT qty=0.01
2025-01-15 14:23:02 | INFO     | trading_bot.orders  | Order placed successfully | orderId=123456 status=FILLED
```

---

## Design Decisions / Assumptions

- **No third-party SDK** — uses raw `requests` for full transparency and control.
- **Separation of concerns**: client layer (HTTP), order layer (business logic), validator layer, CLI layer.
- **Credentials via environment variables** — never hard-coded or in files.
- **USDT-M only** — base URL points to `testnet.binancefuture.com/fapi`.
- **Quantity precision** — passed as-is; users should match the symbol's lot size rules on testnet.
- **STOP_MARKET** implemented as the bonus third order type.

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing/invalid env vars | Clear error message + `sys.exit(1)` |
| Invalid CLI input | Argparse error or validation message |
| Binance API error (e.g. -1121 Invalid symbol) | Logged + printed; exit code 1 |
| Network timeout/failure | Logged + printed; exit code 1 |
