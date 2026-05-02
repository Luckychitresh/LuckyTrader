from __future__ import annotations

from typing import Any


def score_technical(ohlcv: Any, settings: dict[str, Any]) -> tuple[float, list[str], list[str], dict[str, Any]]:
    if ohlcv is None:
        return 0.0, [], ["No technical price history available"], {}

    import pandas as pd

    if ohlcv.empty or "close" not in ohlcv:
        return 0.0, [], ["No technical price history available"], {}

    frame = ohlcv.copy().sort_values("date") if "date" in ohlcv else ohlcv.copy()
    close = frame["close"].astype(float)
    volume = frame["volume"].astype(float) if "volume" in frame else pd.Series(dtype=float)

    rsi = _rsi(close).iloc[-1]
    macd_line, signal_line = _macd(close)
    macd_bullish = macd_line.iloc[-1] > signal_line.iloc[-1] and macd_line.iloc[-2] <= signal_line.iloc[-2]
    short_dma_window = int(settings.get("short_dma", 50))
    long_dma_window = int(settings.get("long_dma", 200))
    short_dma = close.rolling(short_dma_window).mean().iloc[-1]
    long_dma = close.rolling(long_dma_window).mean().iloc[-1]
    last_close = close.iloc[-1]

    score = 0.0
    reasons: list[str] = []
    risks: list[str] = []

    if rsi < float(settings.get("rsi_oversold", 40)):
        score += 25
        reasons.append(f"RSI is constructive at {rsi:.1f}")
    elif rsi > float(settings.get("rsi_overbought", 70)):
        risks.append(f"RSI is extended at {rsi:.1f}")
    else:
        score += 12

    if macd_bullish:
        score += 25
        reasons.append("MACD bullish crossover detected")

    if pd.notna(long_dma) and last_close > long_dma:
        score += 25
        reasons.append(f"Price is above {long_dma_window} DMA")
    elif pd.notna(long_dma):
        risks.append(f"Price is below {long_dma_window} DMA")

    if pd.notna(short_dma) and last_close > short_dma:
        score += 15
        reasons.append(f"Price is above {short_dma_window} DMA")

    if not volume.empty and len(volume) >= 21:
        avg_volume = volume.tail(21).head(20).mean()
        if avg_volume and volume.iloc[-1] >= avg_volume * float(settings.get("volume_surge_ratio", 1.5)):
            score += 10
            reasons.append("Volume is above recent average")

    metrics = {
        "rsi": round(float(rsi), 2) if pd.notna(rsi) else None,
        "macd": round(float(macd_line.iloc[-1]), 4) if pd.notna(macd_line.iloc[-1]) else None,
        "macd_signal": round(float(signal_line.iloc[-1]), 4) if pd.notna(signal_line.iloc[-1]) else None,
        "last_close": round(float(last_close), 2),
        "short_dma": round(float(short_dma), 2) if pd.notna(short_dma) else None,
        "long_dma": round(float(long_dma), 2) if pd.notna(long_dma) else None,
    }
    return min(score, 100.0), reasons, risks, metrics


def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    relative_strength = avg_gain / avg_loss.replace(0, pd.NA)
    return 100 - (100 / (1 + relative_strength))


def _macd(close: pd.Series) -> tuple[pd.Series, pd.Series]:
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema_12 - ema_26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    return macd_line, signal_line
