from __future__ import annotations

import argparse
import asyncio
import logging
from collections import defaultdict
from typing import Any

from analysis.ai_synthesizer import AISynthesizer
from analysis.fundamental import score_fundamental
from analysis.sentiment import score_sentiment
from analysis.technical import score_technical
from collectors.kite_collector import KiteCollector
from collectors.telegram_collector import TelegramCollector
from collectors.tijori_collector import TijoriCollector
from models import AnalysisResult, StockCandidate
from notifier.telegram_bot import TelegramNotifier
from settings import AppConfig, load_config
from storage import StockDatabase

LOGGER = logging.getLogger(__name__)


class StockAssistant:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        market = config.settings.get("market", {})
        self.db = StockDatabase(config.database_path)
        self.kite = KiteCollector(config.kite_api_key, config.kite_access_token, market.get("exchange", "NSE"))
        self.tijori = TijoriCollector(config.tijori_api_key, config.tijori_base_url)
        self.telegram = TelegramCollector(
            config.telegram_api_id,
            config.telegram_api_hash,
            config.telegram_session_name,
        )
        self.ai = AISynthesizer(config.anthropic_api_key, config.anthropic_model)
        self.notifier = TelegramNotifier(config.telegram_bot_token, config.telegram_chat_id)

    async def scan_once(self) -> list[dict[str, Any]]:
        candidates = self._initial_candidates()
        symbols = {candidate.symbol for candidate in candidates}
        mentions = await self.telegram.collect_mentions(
            self.config.settings.get("telegram_channels", []),
            symbols,
        )
        self.db.save_mentions(mentions)

        mentions_by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for mention in mentions:
            mentions_by_symbol[mention["symbol"]].append(mention)

        recommendations: list[dict[str, Any]] = []
        for candidate in candidates:
            result = self._analyze_candidate(candidate, mentions_by_symbol.get(candidate.symbol, []))
            LOGGER.info("Scored %s at %.1f", candidate.symbol, result.total_score)
            if result.total_score < float(self.config.settings.get("scoring", {}).get("buy_threshold", 72)):
                continue

            recommendation = self.ai.synthesize(result)
            self.db.save_recommendation(recommendation)
            await self.notifier.send_recommendation(recommendation)
            recommendations.append(recommendation)
        return recommendations

    def _initial_candidates(self) -> list[StockCandidate]:
        watchlist = self.config.settings.get("watchlist", [])
        candidates = [StockCandidate(symbol=str(symbol).upper()) for symbol in watchlist]
        if not candidates:
            LOGGER.warning("No watchlist configured")
        return candidates

    def _analyze_candidate(self, candidate: StockCandidate, mentions: list[dict[str, Any]]) -> AnalysisResult:
        symbol = candidate.symbol
        quote = self.kite.quote(symbol)
        ohlcv = self.kite.historical_ohlcv(symbol)
        fundamentals = self.tijori.fundamentals(symbol)
        news = self.tijori.news(symbol)
        peers = self.tijori.peers(symbol)

        if quote:
            self.db.save_payload("price_snapshots", symbol, quote)
        if fundamentals:
            self.db.save_payload("fundamentals", symbol, fundamentals)

        settings = self.config.settings
        technical_score, technical_reasons, technical_risks, technical_metrics = score_technical(
            ohlcv,
            settings.get("technical", {}),
        )
        fundamental_score, fundamental_reasons, fundamental_risks, fundamental_metrics = score_fundamental(
            fundamentals,
            settings.get("fundamental", {}),
        )
        sentiment_score, telegram_score, sentiment_reasons, sentiment_risks, sentiment_metrics = score_sentiment(
            news,
            mentions,
            settings.get("sentiment", {}),
        )

        weights = settings.get("scoring", {}).get("dimensions", {})
        total = (
            technical_score * float(weights.get("technical", 0.30))
            + fundamental_score * float(weights.get("fundamental", 0.35))
            + sentiment_score * float(weights.get("sentiment", 0.20))
            + telegram_score * float(weights.get("telegram", 0.15))
        )

        reasons = technical_reasons + fundamental_reasons + sentiment_reasons
        risks = technical_risks + fundamental_risks + sentiment_risks
        payload = {
            "symbol": symbol,
            "source": candidate.source,
            "quote": quote,
            "technical_metrics": technical_metrics,
            "fundamental_metrics": fundamental_metrics,
            "sentiment_metrics": sentiment_metrics,
            "scores": {
                "technical": technical_score,
                "fundamental": fundamental_score,
                "sentiment": sentiment_score,
                "telegram": telegram_score,
                "total": total,
            },
            "reasons": reasons,
            "risks": risks,
            "news": news[:10],
            "peers": peers[:10],
            "telegram_mentions": mentions[:10],
        }
        return AnalysisResult(
            symbol=symbol,
            technical_score=technical_score,
            fundamental_score=fundamental_score,
            sentiment_score=sentiment_score,
            telegram_score=telegram_score,
            total_score=round(total, 2),
            reasons=reasons,
            risks=risks,
            payload=payload,
        )


async def run_once() -> list[dict[str, Any]]:
    config = load_config()
    configure_logging(config.log_level)
    assistant = StockAssistant(config)
    recommendations = await assistant.scan_once()
    LOGGER.info("Scan complete; recommendations=%d", len(recommendations))
    return recommendations


async def run_scheduler() -> None:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler

    config = load_config()
    configure_logging(config.log_level)
    assistant = StockAssistant(config)
    interval = int(config.settings.get("market", {}).get("scan_interval_minutes", 15))
    scheduler = AsyncIOScheduler(timezone=config.settings.get("market", {}).get("timezone", "Asia/Kolkata"))
    scheduler.add_job(assistant.scan_once, "interval", minutes=interval)
    scheduler.start()
    LOGGER.info("Scheduler started with %d minute interval", interval)
    await assistant.scan_once()
    while True:
        await asyncio.sleep(3600)


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the LuckyTrader stock assistant")
    parser.add_argument("--once", action="store_true", help="Run one scan and exit")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.once:
        asyncio.run(run_once())
    else:
        asyncio.run(run_scheduler())


if __name__ == "__main__":
    main()
