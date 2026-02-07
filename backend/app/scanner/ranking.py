"""
Composite Ranking System
=========================

Combines CANSLIM, Minervini, and Pivot scores into a final composite rank.

Weighting philosophy (inspired by O'Neil + Minervini):
- Fundamentals matter most (CANSLIM): 35%
- Trend quality (Minervini): 30%
- Chart setup / Pivot proximity: 25%
- Relative Strength: 10% (already factored into both, but given direct weight too)

Stocks are classified as:
- "actionable": Near a buy pivot (within buy zone), meets most criteria
- "watchlist": Good fundamentals/trend but extended from pivot or building base
"""

import logging
from datetime import datetime
from ..models.stock import ScanResult, TechnicalData, StockFundamentals, PivotAnalysis

logger = logging.getLogger(__name__)

# Composite score weights
CANSLIM_WEIGHT = 0.35
MINERVINI_WEIGHT = 0.30
PIVOT_WEIGHT = 0.25
RS_WEIGHT = 0.10


def compute_composite_score(
    canslim_score: float,
    minervini_score: float,
    pivot_score: float,
    rs_rating: float,
) -> float:
    """Compute final composite score (0-100)."""
    composite = (
        canslim_score * CANSLIM_WEIGHT
        + minervini_score * MINERVINI_WEIGHT
        + pivot_score * PIVOT_WEIGHT
        + rs_rating * RS_WEIGHT
    )
    return round(min(100, max(0, composite)), 2)


def compute_pivot_score(pivot: PivotAnalysis | None) -> float:
    """
    Score the chart pattern/pivot setup (0-100).

    Highest scores for:
    - Near pivot with volatility contraction
    - Classic patterns (VCP, cup with handle)
    - Tight bases with low depth
    """
    if pivot is None:
        return 20.0  # No pattern detected - base score

    score = 30.0  # Base score for having any pattern

    # Pattern quality bonus
    pattern_bonus = {
        "VCP": 20,
        "Cup with Handle": 18,
        "High Tight Flag": 25,  # Rare but powerful
        "Flat Base": 15,
        "Double Bottom": 12,
    }
    score += pattern_bonus.get(pivot.pattern, 10)

    # Proximity to pivot (most important factor)
    dist = pivot.current_distance_to_pivot_pct
    if -2.0 <= dist <= 0:
        score += 25  # Just below pivot - ideal
    elif 0 < dist <= 5.0:
        score += 20  # In buy zone above pivot
    elif -5.0 <= dist < -2.0:
        score += 15  # Approaching pivot
    elif -10.0 <= dist < -5.0:
        score += 8  # Building toward pivot
    elif dist > 5.0:
        score += 3  # Extended

    # Volatility contraction bonus
    if pivot.volatility_contracting:
        score += 10

    # Base depth quality (shallower = stronger)
    if pivot.base_depth_pct <= 15:
        score += 5
    elif pivot.base_depth_pct <= 25:
        score += 3

    return min(100, score)


def classify_stock(
    composite_score: float,
    pivot: PivotAnalysis | None,
    minervini_passed: bool,
) -> str:
    """
    Classify stock as 'actionable' or 'watchlist'.

    Actionable: Near a pivot, in a confirmed Stage 2 uptrend, strong fundamentals.
    Watchlist: Good stock but either extended or still building a base.
    """
    if pivot and pivot.is_actionable and minervini_passed and composite_score >= 50:
        return "actionable"
    return "watchlist"


def build_scan_result(
    ticker: str,
    name: str,
    exchange: str,
    price: float,
    volume: int,
    market_cap: float,
    technicals: TechnicalData,
    fundamentals: StockFundamentals,
    canslim_result: dict,
    minervini_result: dict,
    pivot: PivotAnalysis | None,
    rs_rating: float,
) -> ScanResult:
    """Build a complete ScanResult from all analysis components."""
    canslim_score = canslim_result["score"]
    minervini_score = minervini_result["score"]
    pivot_score = compute_pivot_score(pivot)
    composite = compute_composite_score(canslim_score, minervini_score, pivot_score, rs_rating)

    category = classify_stock(composite, pivot, minervini_result["passed"])

    return ScanResult(
        ticker=ticker,
        name=name,
        exchange=exchange,
        scan_date=datetime.now(),
        price=price,
        volume=volume,
        avg_volume_50d=technicals.avg_volume_50d,
        market_cap=market_cap,
        roe=fundamentals.roe,
        eps_growth_quarterly=fundamentals.eps_quarterly_yoy_growth,
        eps_growth_annual=fundamentals.eps_annual_growth_5yr or fundamentals.eps_annual_growth_3yr,
        revenue_growth=fundamentals.revenue_quarterly_yoy_growth,
        pe_ratio=fundamentals.pe_ratio,
        profit_margin=fundamentals.profit_margin,
        debt_to_equity=fundamentals.debt_to_equity,
        rs_rating=rs_rating,
        sma_50=technicals.sma_50,
        sma_150=technicals.sma_150,
        sma_200=technicals.sma_200,
        pct_from_52wk_high=technicals.pct_from_52wk_high,
        pct_from_52wk_low=technicals.pct_from_52wk_low,
        canslim_score=canslim_score,
        minervini_score=minervini_score,
        pivot_score=pivot_score,
        composite_score=composite,
        pivot_pattern=pivot.pattern if pivot else "",
        pivot_price=pivot.pivot_price if pivot else 0.0,
        distance_to_pivot_pct=pivot.current_distance_to_pivot_pct if pivot else 0.0,
        category=category,
        rank=0,  # Set during final ranking
    )


def rank_and_select_top(
    results: list[ScanResult],
    top_n: int = 30,
) -> list[ScanResult]:
    """
    Rank all scan results and select top N.

    Primary sort: composite_score (descending)
    Tiebreaker: RS rating, then CANSLIM score
    """
    # Sort by composite score descending
    results.sort(
        key=lambda r: (r.composite_score, r.rs_rating, r.canslim_score),
        reverse=True,
    )

    # Assign ranks
    for i, result in enumerate(results):
        result.rank = i + 1

    # Return top N
    top = results[:top_n]
    logger.info(
        f"Selected top {len(top)} stocks. "
        f"Actionable: {sum(1 for r in top if r.category == 'actionable')}, "
        f"Watchlist: {sum(1 for r in top if r.category == 'watchlist')}"
    )

    return top
