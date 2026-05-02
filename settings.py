from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parent

DEFAULT_SETTINGS: dict[str, Any] = {
    "market": {
        "exchange": "NSE",
        "timezone": "Asia/Kolkata",
        "scan_interval_minutes": 15,
    },
    "watchlist": ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK"],
    "telegram_channels": [],
    "scoring": {
        "buy_threshold": 72,
        "dimensions": {
            "technical": 0.30,
            "fundamental": 0.35,
            "sentiment": 0.20,
            "telegram": 0.15,
        },
    },
    "technical": {
        "rsi_oversold": 40,
        "rsi_overbought": 70,
        "volume_surge_ratio": 1.5,
        "long_dma": 200,
        "short_dma": 50,
    },
    "fundamental": {
        "max_debt_to_equity": 1.0,
        "min_revenue_growth_pct": 8,
        "min_promoter_holding_pct": 40,
        "fair_pe_max": 45,
    },
    "sentiment": {
        "positive_words": ["beat", "growth", "upgrade", "expansion", "profit", "order", "approval"],
        "negative_words": ["fraud", "default", "downgrade", "loss", "probe", "penalty", "resignation"],
    },
}


@dataclass(frozen=True)
class AppConfig:
    settings: dict[str, Any]
    database_path: Path
    log_level: str
    kite_api_key: str | None
    kite_api_secret: str | None
    kite_access_token: str | None
    tijori_api_key: str | None
    tijori_base_url: str | None
    telegram_api_id: int | None
    telegram_api_hash: str | None
    telegram_session_name: str
    telegram_bot_token: str | None
    telegram_chat_id: str | None
    anthropic_api_key: str | None
    anthropic_model: str


def _optional_int(value: str | None) -> int | None:
    if not value:
        return None
    return int(value)


def load_config() -> AppConfig:
    load_env(ROOT_DIR / ".env")

    settings_path = Path(os.getenv("SETTINGS_PATH", "config/settings.yaml"))
    if not settings_path.is_absolute():
        settings_path = ROOT_DIR / settings_path

    settings = load_settings(settings_path)

    database_path = Path(os.getenv("DATABASE_PATH", "data/stocks.db"))
    if not database_path.is_absolute():
        database_path = ROOT_DIR / database_path

    return AppConfig(
        settings=settings,
        database_path=database_path,
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        kite_api_key=os.getenv("KITE_API_KEY") or None,
        kite_api_secret=os.getenv("KITE_API_SECRET") or None,
        kite_access_token=os.getenv("KITE_ACCESS_TOKEN") or None,
        tijori_api_key=os.getenv("TIJORI_API_KEY") or None,
        tijori_base_url=os.getenv("TIJORI_BASE_URL") or None,
        telegram_api_id=_optional_int(os.getenv("TELEGRAM_API_ID")),
        telegram_api_hash=os.getenv("TELEGRAM_API_HASH") or None,
        telegram_session_name=os.getenv("TELEGRAM_SESSION_NAME", "stock_assistant"),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN") or None,
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID") or None,
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY") or None,
        anthropic_model=os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest"),
    )


def load_env(path: Path) -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv(path)
        return
    except ModuleNotFoundError:
        pass

    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_settings(path: Path) -> dict[str, Any]:
    if not path.exists():
        return DEFAULT_SETTINGS.copy()
    try:
        import yaml

        with path.open("r", encoding="utf-8") as file:
            loaded = yaml.safe_load(file) or {}
        return loaded
    except ModuleNotFoundError:
        return DEFAULT_SETTINGS.copy()
