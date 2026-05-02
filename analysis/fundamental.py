from __future__ import annotations

from typing import Any


def score_fundamental(data: dict[str, Any], settings: dict[str, Any]) -> tuple[float, list[str], list[str], dict[str, Any]]:
    if not data:
        return 0.0, [], ["No fundamental data available"], {}

    metrics = _normalize_metrics(data)
    score = 0.0
    reasons: list[str] = []
    risks: list[str] = []

    revenue_growth = metrics.get("revenue_growth_pct")
    if revenue_growth is not None and revenue_growth >= float(settings.get("min_revenue_growth_pct", 8)):
        score += 30
        reasons.append(f"Revenue growth is {revenue_growth:.1f}%")
    elif revenue_growth is not None:
        risks.append(f"Revenue growth is modest at {revenue_growth:.1f}%")

    debt_to_equity = metrics.get("debt_to_equity")
    if debt_to_equity is not None and debt_to_equity <= float(settings.get("max_debt_to_equity", 1.0)):
        score += 25
        reasons.append(f"Debt-to-equity is manageable at {debt_to_equity:.2f}")
    elif debt_to_equity is not None:
        risks.append(f"Debt-to-equity is elevated at {debt_to_equity:.2f}")

    promoter_holding = metrics.get("promoter_holding_pct")
    if promoter_holding is not None and promoter_holding >= float(settings.get("min_promoter_holding_pct", 40)):
        score += 25
        reasons.append(f"Promoter holding is {promoter_holding:.1f}%")
    elif promoter_holding is not None:
        risks.append(f"Promoter holding is low at {promoter_holding:.1f}%")

    pe = metrics.get("pe")
    if pe is not None and 0 < pe <= float(settings.get("fair_pe_max", 45)):
        score += 20
        reasons.append(f"P/E looks reasonable at {pe:.1f}")
    elif pe is not None:
        risks.append(f"P/E is expensive or invalid at {pe:.1f}")

    return min(score, 100.0), reasons, risks, metrics


def _normalize_metrics(data: dict[str, Any]) -> dict[str, float | None]:
    return {
        "revenue_growth_pct": _first_number(data, "revenue_growth_pct", "revenueGrowth", "sales_growth"),
        "debt_to_equity": _first_number(data, "debt_to_equity", "debtToEquity"),
        "promoter_holding_pct": _first_number(data, "promoter_holding_pct", "promoterHolding"),
        "pe": _first_number(data, "pe", "price_to_earnings", "trailingPE"),
    }


def _first_number(data: dict[str, Any], *keys: str) -> float | None:
    for key in keys:
        value = data.get(key)
        if value is None:
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    return None

