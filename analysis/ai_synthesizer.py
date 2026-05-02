from __future__ import annotations

import json
import logging
from typing import Any

from models import AnalysisResult

LOGGER = logging.getLogger(__name__)


class AISynthesizer:
    def __init__(self, api_key: str | None, model: str) -> None:
        self.api_key = api_key
        self.model = model

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def synthesize(self, result: AnalysisResult) -> dict[str, Any]:
        if not self.enabled:
            return fallback_report(result)

        try:
            from anthropic import Anthropic

            client = Anthropic(api_key=self.api_key)
            message = client.messages.create(
                model=self.model,
                max_tokens=900,
                temperature=0.2,
                system=(
                    "You are a cautious Indian equity research assistant. "
                    "Return a concise BUY/WATCH/SKIP report. Do not provide trade execution instructions."
                ),
                messages=[
                    {
                        "role": "user",
                        "content": (
                            "Analyze this stock candidate and produce a practical report with verdict, "
                            "key reasons, risks, suggested entry range, and invalidation conditions.\n\n"
                            f"{json.dumps(result.payload, indent=2, default=str)}"
                        ),
                    }
                ],
            )
            report = "".join(block.text for block in message.content if getattr(block, "type", "") == "text")
            return {
                "symbol": result.symbol,
                "verdict": "BUY" if result.total_score >= 72 else "WATCH",
                "score": result.total_score,
                "entry_range": _entry_range(result),
                "report": report.strip(),
                "source": "anthropic",
            }
        except Exception:
            LOGGER.exception("Claude synthesis failed for %s; using fallback report", result.symbol)
            return fallback_report(result)


def fallback_report(result: AnalysisResult) -> dict[str, Any]:
    verdict = "BUY" if result.total_score >= 72 else "WATCH" if result.total_score >= 55 else "SKIP"
    report = (
        f"{verdict} {result.symbol} | Score: {result.total_score:.1f}/100\n"
        f"Reasons: {', '.join(result.reasons) or 'Insufficient positive evidence'}\n"
        f"Risks: {', '.join(result.risks) or 'No major automated red flags found'}\n"
        "Invalidation: price trend breaks down, fundamentals deteriorate, or negative news emerges."
    )
    return {
        "symbol": result.symbol,
        "verdict": verdict,
        "score": result.total_score,
        "entry_range": _entry_range(result),
        "report": report,
        "source": "fallback",
    }


def _entry_range(result: AnalysisResult) -> str | None:
    last_close = result.payload.get("technical_metrics", {}).get("last_close")
    if last_close is None:
        return None
    lower = float(last_close) * 0.98
    upper = float(last_close) * 1.01
    return f"{lower:.2f}-{upper:.2f}"

