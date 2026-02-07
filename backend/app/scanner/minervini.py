"""
Mark Minervini's Trend Template Criteria
=========================================

From "Trade Like a Stock Market Wizard" and "Think & Trade Like a Champion":

The Trend Template identifies stocks in a confirmed Stage 2 uptrend.
ALL criteria must be met for a stock to pass:

1. Current price > 150-day (30-week) moving average
2. Current price > 200-day (40-week) moving average
3. 150-day MA > 200-day MA
4. 200-day MA trending UP for at least 1 month (prefer 4-5 months)
5. 50-day (10-week) MA > 150-day MA AND > 200-day MA
6. Current price > 50-day MA
7. Current price at least 25% above 52-week low (can be >30%)
8. Current price within 25% of 52-week high (closer = better)
9. Relative Strength rating > 70 (prefer 80+)

Scoring: Each criterion contributes to the Minervini Score.
Stocks meeting ALL criteria = perfect score.
Additional quality bonuses for stronger setups.
"""

import logging
from ..models.stock import TechnicalData

logger = logging.getLogger(__name__)

# Criterion weights (total = 100)
WEIGHTS = {
    "price_above_150ma": 10,
    "price_above_200ma": 10,
    "ma150_above_200ma": 10,
    "ma200_trending_up": 12,
    "ma50_above_150_200": 12,
    "price_above_50ma": 10,
    "above_52wk_low_25pct": 12,
    "within_25pct_of_high": 12,
    "rs_above_70": 12,
}


def evaluate_minervini(tech: TechnicalData) -> dict:
    """
    Evaluate a stock against all Minervini Trend Template criteria.

    Returns dict with:
    - score: 0-100 (weighted score across all criteria)
    - passed: bool (whether ALL criteria are met)
    - criteria: dict of individual criterion results
    - quality_bonus: additional points for exceptional setups
    """
    criteria = {}
    score = 0.0

    # 1. Current price above 150-day MA
    criteria["price_above_150ma"] = tech.price_above_150
    if tech.price_above_150:
        score += WEIGHTS["price_above_150ma"]

    # 2. Current price above 200-day MA
    criteria["price_above_200ma"] = tech.price_above_200
    if tech.price_above_200:
        score += WEIGHTS["price_above_200ma"]

    # 3. 150-day MA above 200-day MA
    criteria["ma150_above_200ma"] = tech.sma_150_above_200
    if tech.sma_150_above_200:
        score += WEIGHTS["ma150_above_200ma"]

    # 4. 200-day MA trending up for at least 1 month
    # sma_200_slope > 0 means upward trend
    ma200_up = tech.sma_200_slope > 0
    criteria["ma200_trending_up"] = ma200_up
    if ma200_up:
        score += WEIGHTS["ma200_trending_up"]

    # 5. 50-day MA above both 150-day and 200-day MA
    ma_stacking = tech.sma_50_above_150 and (tech.sma_50 > tech.sma_200)
    criteria["ma50_above_150_200"] = ma_stacking
    if ma_stacking:
        score += WEIGHTS["ma50_above_150_200"]

    # 6. Current price above 50-day MA
    criteria["price_above_50ma"] = tech.price_above_50
    if tech.price_above_50:
        score += WEIGHTS["price_above_50ma"]

    # 7. Current price at least 25% above 52-week low
    above_low_25 = tech.pct_from_52wk_low >= 25.0
    criteria["above_52wk_low_25pct"] = above_low_25
    if above_low_25:
        score += WEIGHTS["above_52wk_low_25pct"]

    # 8. Current price within 25% of 52-week high
    within_high_25 = tech.pct_from_52wk_high >= -25.0
    criteria["within_25pct_of_high"] = within_high_25
    if within_high_25:
        score += WEIGHTS["within_25pct_of_high"]

    # 9. RS Rating above 70
    rs_pass = tech.rs_rating >= 70
    criteria["rs_above_70"] = rs_pass
    if rs_pass:
        score += WEIGHTS["rs_above_70"]

    # Quality bonuses (up to +15 extra points for exceptional setups)
    quality_bonus = 0.0

    # Bonus: RS >= 80 (O'Neil's preferred threshold)
    if tech.rs_rating >= 80:
        quality_bonus += 3.0

    # Bonus: RS >= 90 (elite relative strength)
    if tech.rs_rating >= 90:
        quality_bonus += 3.0

    # Bonus: Within 10% of 52-week high (tighter = better)
    if tech.pct_from_52wk_high >= -10.0:
        quality_bonus += 3.0

    # Bonus: At least 30% above 52-week low (stronger uptrend)
    if tech.pct_from_52wk_low >= 30.0:
        quality_bonus += 2.0

    # Bonus: Perfect MA stacking with good separation
    if (
        tech.price_above_50
        and tech.sma_50_above_150
        and tech.sma_150_above_200
        and tech.sma_200_slope > 0.5
    ):
        quality_bonus += 4.0

    all_passed = all(criteria.values())

    return {
        "score": min(100, score + quality_bonus),
        "passed": all_passed,
        "criteria": criteria,
        "quality_bonus": quality_bonus,
        "criteria_met": sum(1 for v in criteria.values() if v),
        "criteria_total": len(criteria),
    }
