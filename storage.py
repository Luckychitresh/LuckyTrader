from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


class StockDatabase:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS price_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    captured_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS fundamentals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    captured_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS telegram_mentions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    channel TEXT NOT NULL,
                    mentioned_at TEXT,
                    message TEXT NOT NULL,
                    captured_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS recommendations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    verdict TEXT NOT NULL,
                    score REAL NOT NULL,
                    entry_range TEXT,
                    report TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def save_payload(self, table: str, symbol: str, payload: dict[str, Any]) -> None:
        allowed = {"price_snapshots", "fundamentals"}
        if table not in allowed:
            raise ValueError(f"Unsupported payload table: {table}")
        with self.connect() as connection:
            connection.execute(
                f"INSERT INTO {table} (symbol, captured_at, payload_json) VALUES (?, ?, ?)",
                (symbol, now_iso(), json.dumps(payload, default=str)),
            )

    def save_mentions(self, mentions: list[dict[str, Any]]) -> None:
        if not mentions:
            return
        with self.connect() as connection:
            connection.executemany(
                """
                INSERT INTO telegram_mentions
                    (symbol, channel, mentioned_at, message, captured_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        mention["symbol"],
                        mention.get("channel", ""),
                        mention.get("mentioned_at"),
                        mention.get("message", ""),
                        now_iso(),
                    )
                    for mention in mentions
                ],
            )

    def save_recommendation(self, recommendation: dict[str, Any]) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO recommendations
                    (symbol, verdict, score, entry_range, report, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    recommendation["symbol"],
                    recommendation["verdict"],
                    recommendation["score"],
                    recommendation.get("entry_range"),
                    recommendation["report"],
                    json.dumps(recommendation, default=str),
                    now_iso(),
                ),
            )


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

