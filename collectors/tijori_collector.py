from __future__ import annotations

import logging
from typing import Any

LOGGER = logging.getLogger(__name__)


class TijoriCollector:
    def __init__(self, api_key: str | None, base_url: str | None) -> None:
        self.api_key = api_key
        self.base_url = (base_url or "").rstrip("/")

    @property
    def enabled(self) -> bool:
        return bool(self.api_key and self.base_url)

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.enabled:
            raise RuntimeError("Tijori credentials are missing")
        import requests

        response = requests.get(
            f"{self.base_url}{path}",
            headers={"Authorization": f"Bearer {self.api_key}"},
            params=params or {},
            timeout=20,
        )
        response.raise_for_status()
        return response.json()

    def fundamentals(self, symbol: str) -> dict[str, Any]:
        if not self.enabled:
            LOGGER.info("Skipping Tijori fundamentals for %s because credentials are missing", symbol)
            return {}
        return self._get(f"/stocks/{symbol}/fundamentals")

    def news(self, symbol: str) -> list[dict[str, Any]]:
        if not self.enabled:
            LOGGER.info("Skipping Tijori news for %s because credentials are missing", symbol)
            return []
        data = self._get(f"/stocks/{symbol}/news")
        if isinstance(data, list):
            return data
        return data.get("items", [])

    def peers(self, symbol: str) -> list[dict[str, Any]]:
        if not self.enabled:
            return []
        data = self._get(f"/stocks/{symbol}/peers")
        if isinstance(data, list):
            return data
        return data.get("items", [])
