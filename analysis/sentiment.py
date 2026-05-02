from __future__ import annotations

from typing import Any


def score_sentiment(
    news: list[dict[str, Any]],
    mentions: list[dict[str, Any]],
    settings: dict[str, Any],
) -> tuple[float, float, list[str], list[str], dict[str, Any]]:
    positive_words = {word.lower() for word in settings.get("positive_words", [])}
    negative_words = {word.lower() for word in settings.get("negative_words", [])}
    text_items = [_news_text(item) for item in news] + [item.get("message", "") for item in mentions]
    text = " ".join(text_items).lower()

    positive_hits = sorted(word for word in positive_words if word in text)
    negative_hits = sorted(word for word in negative_words if word in text)

    sentiment_score = 50.0
    sentiment_score += min(len(positive_hits) * 10, 30)
    sentiment_score -= min(len(negative_hits) * 15, 45)

    telegram_score = min(len(mentions) * 25, 100)

    reasons: list[str] = []
    risks: list[str] = []
    if positive_hits:
        reasons.append(f"Positive language found: {', '.join(positive_hits[:5])}")
    if mentions:
        reasons.append(f"Telegram mentions in last scan: {len(mentions)}")
    if negative_hits:
        risks.append(f"Negative language found: {', '.join(negative_hits[:5])}")

    payload = {
        "positive_hits": positive_hits,
        "negative_hits": negative_hits,
        "news_count": len(news),
        "telegram_mentions": len(mentions),
    }
    return max(0.0, min(sentiment_score, 100.0)), telegram_score, reasons, risks, payload


def _news_text(item: dict[str, Any]) -> str:
    return " ".join(
        str(item.get(key, ""))
        for key in ("title", "headline", "summary", "description")
        if item.get(key)
    )

