from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any

LOGGER = logging.getLogger(__name__)

MENTION_RE = re.compile(r"(?<![A-Z0-9])(?:NSE:|BSE:)?([A-Z]{2,12})(?![A-Z0-9])")


class TelegramCollector:
    def __init__(self, api_id: int | None, api_hash: str | None, session_name: str) -> None:
        self.api_id = api_id
        self.api_hash = api_hash
        self.session_name = session_name

    @property
    def enabled(self) -> bool:
        return bool(self.api_id and self.api_hash)

    async def collect_mentions(
        self,
        channels: list[str],
        symbols: set[str],
        hours: int = 48,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        if not channels or not self.enabled:
            LOGGER.info("Skipping Telegram reader because channels or credentials are missing")
            return []

        from telethon import TelegramClient

        since = datetime.now(timezone.utc) - timedelta(hours=hours)
        mentions: list[dict[str, Any]] = []
        async with TelegramClient(self.session_name, self.api_id, self.api_hash) as client:
            for channel in channels:
                async for message in client.iter_messages(channel, limit=limit):
                    if not message.message:
                        continue
                    message_date = message.date
                    if message_date and message_date < since:
                        continue
                    found = extract_symbol_mentions(message.message, symbols)
                    for symbol in found:
                        mentions.append(
                            {
                                "symbol": symbol,
                                "channel": channel,
                                "mentioned_at": message_date.isoformat() if message_date else None,
                                "message": message.message[:1000],
                            }
                        )
        return mentions


def extract_symbol_mentions(text: str, symbols: set[str]) -> list[str]:
    candidates = {match.group(1).upper() for match in MENTION_RE.finditer(text.upper())}
    return sorted(candidates & symbols)

