from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class StockCandidate:
    symbol: str
    source: str = "watchlist"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AnalysisResult:
    symbol: str
    technical_score: float
    fundamental_score: float
    sentiment_score: float
    telegram_score: float
    total_score: float
    reasons: list[str]
    risks: list[str]
    payload: dict[str, Any]

