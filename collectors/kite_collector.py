from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

LOGGER = logging.getLogger(__name__)


class KiteCollector:
    def __init__(self, api_key: str | None, access_token: str | None, exchange: str = "NSE") -> None:
        self.api_key = api_key
        self.access_token = access_token
        self.exchange = exchange
        self._client = None

    @property
    def enabled(self) -> bool:
        return bool(self.api_key and self.access_token)

    def _kite(self) -> Any:
        if not self.enabled:
            raise RuntimeError("Kite credentials are missing")
        if self._client is None:
            from kiteconnect import KiteConnect

            client = KiteConnect(api_key=self.api_key)
            client.set_access_token(self.access_token)
            self._client = client
        return self._client

    def quote(self, symbol: str) -> dict[str, Any]:
        if not self.enabled:
            LOGGER.info("Skipping Kite quote for %s because credentials are missing", symbol)
            return {}
        instrument = f"{self.exchange}:{symbol}"
        data = self._kite().quote([instrument])
        return data.get(instrument, {})

    def historical_ohlcv(self, symbol: str, days: int = 260, interval: str = "day") -> Any:
        if not self.enabled:
            LOGGER.info("Skipping Kite historical data for %s because credentials are missing", symbol)
            return None

        import pandas as pd

        kite = self._kite()
        instruments = kite.instruments(self.exchange)
        token = next(
            (
                item["instrument_token"]
                for item in instruments
                if item.get("tradingsymbol") == symbol
            ),
            None,
        )
        if token is None:
            LOGGER.warning("No Kite instrument token found for %s", symbol)
            return pd.DataFrame()

        to_date = datetime.now()
        from_date = to_date - timedelta(days=days)
        candles = kite.historical_data(token, from_date, to_date, interval)
        return pd.DataFrame(candles)

    def discover_equity_symbols(self) -> list[str]:
        if not self.enabled:
            return []
        instruments = self._kite().instruments(self.exchange)
        return sorted(
            {
                item["tradingsymbol"]
                for item in instruments
                if item.get("segment") == f"{self.exchange}" and item.get("instrument_type") == "EQ"
            }
        )
