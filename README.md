# LuckyTrader Stock Assistant

Personal AI stock research assistant for Indian markets. Phase 1 scans a configured watchlist plus Telegram mentions, scores each candidate, asks Claude for high-conviction BUY reports, sends Telegram alerts, and logs recommendations in SQLite.

This project is research tooling only. It does not place trades and should not be treated as financial advice.

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill `.env` with the credentials you have. The app can run without credentials, but integrations that need missing keys will be skipped.

## Run A Scan

```bash
python scheduler.py --once
```

Run the continuous scheduler:

```bash
python scheduler.py
```

## Kite Daily Auth

```bash
python scripts/daily_auth.py
```

Open the printed login URL, complete Zerodha login, then paste the `request_token` when prompted. Put the generated access token in `.env` as `KITE_ACCESS_TOKEN`.

## Telegram Reader

Add channels in `config/settings.yaml`:

```yaml
telegram_channels:
  - "@SomeChannel"
```

On first use, Telethon may ask for phone and OTP to create a local `.session` file.

## Main Files

- `scheduler.py` orchestrates collection, scoring, AI synthesis, notification, and persistence.
- `collectors/` contains Kite, Tijori, and Telegram data adapters.
- `analysis/` contains technical, fundamental, sentiment, and Claude synthesis logic.
- `notifier/telegram_bot.py` sends alerts.
- `data/stocks.db` is created automatically.

