from __future__ import annotations

import logging

LOGGER = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(self, bot_token: str | None, chat_id: str | None) -> None:
        self.bot_token = bot_token
        self.chat_id = chat_id

    @property
    def enabled(self) -> bool:
        return bool(self.bot_token and self.chat_id)

    async def send_recommendation(self, recommendation: dict) -> None:
        if not self.enabled:
            LOGGER.info("Telegram bot credentials missing; alert not sent")
            return

        from telegram import Bot

        bot = Bot(self.bot_token)
        message = _format_message(recommendation)
        await bot.send_message(chat_id=self.chat_id, text=message, disable_web_page_preview=True)


def _format_message(recommendation: dict) -> str:
    entry = recommendation.get("entry_range") or "n/a"
    return (
        f"{recommendation['verdict']} {recommendation['symbol']}\n"
        f"Score: {recommendation['score']:.1f}/100\n"
        f"Entry range: {entry}\n\n"
        f"{recommendation['report']}"
    )

