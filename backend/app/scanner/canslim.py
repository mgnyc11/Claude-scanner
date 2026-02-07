"""
William O'Neil's CANSLIM Methodology
======================================

From "How to Make Money in Stocks":

C - Current quarterly earnings per share: Up 25%+ YoY, accelerating preferred
A - Annual earnings growth: 25%+ growth rate over past 3-5 years
N - New products, management, or price highs: Stock near or making new highs
S - Supply and demand: Look for tight supply (lower float), rising volume on up days
L - Leader or laggard: RS Rating 80+ (leaders outperform 80% of all stocks)
I - Institutional sponsorship: Increasing number of quality institutional owners
M - Market direction: Buy in confirmed uptrends, avoid corrections

Each criterion is scored independently. The composite CANSLIM score weights
each factor based on O'Neil's emphasis (earnings quality is paramount).
"""

import logging
from ..models.stock import StockFundamentals, TechnicalData

logger = logging.getLogger(__name__)

# CANSLIM criterion weights (total = 100)
WEIGHTS = {
    "C_quarterly_eps": 20,  # Current quarterly EPS - most important per O'Neil
    "A_annual_eps": 18,  # Annual EPS growth
    "N_new_highs": 12,  # Near new highs / new products
    "S_supply_demand": 12,  # Supply/demand dynamics
    "L_leader": 15,  # Leadership (RS rating)
    "I_institutional": 10,  # Institutional quality
    "M_market": 13,  # Market direction
}


def evaluate_canslim(
    fundamentals: StockFundamentals,
    technicals: TechnicalData,
    market_in_uptrend: bool = True,
) -> dict:
    """
    Evaluate a stock against CANSLIM criteria.

    Returns dict with:
    - score: 0-100 weighted score
    - criteria: dict of individual criterion results and sub-scores
    - grade: A/B/C/D/F overall grade
    """
    criteria = {}
    score = 0.0

    # ========================================================================
    # C - CURRENT QUARTERLY EARNINGS PER SHARE
    # ========================================================================
    # O'Neil wants 25%+ YoY quarterly EPS growth, with acceleration preferred
    c_score = 0.0
    eps_q_growth = fundamentals.eps_quarterly_yoy_growth

    if eps_q_growth is not None:
        if eps_q_growth >= 50:
            c_score = 1.0  # Exceptional
        elif eps_q_growth >= 25:
            c_score = 0.8  # Meets threshold
        elif eps_q_growth >= 15:
            c_score = 0.5  # Approaching
        elif eps_q_growth >= 0:
            c_score = 0.2  # Positive but weak
        # Bonus for revenue confirmation
        if fundamentals.revenue_quarterly_yoy_growth and fundamentals.revenue_quarterly_yoy_growth >= 25:
            c_score = min(1.0, c_score + 0.15)

    criteria["C_quarterly_eps"] = {
        "passed": c_score >= 0.8,
        "score": c_score,
        "eps_growth": eps_q_growth,
        "description": "Current quarterly EPS growth (target: 25%+ YoY)",
    }
    score += c_score * WEIGHTS["C_quarterly_eps"]

    # ========================================================================
    # A - ANNUAL EARNINGS GROWTH
    # ========================================================================
    # 25%+ annual EPS growth over past 3-5 years
    a_score = 0.0
    annual_growth = fundamentals.eps_annual_growth_5yr or fundamentals.eps_annual_growth_3yr

    if annual_growth is not None:
        if annual_growth >= 30:
            a_score = 1.0
        elif annual_growth >= 25:
            a_score = 0.8
        elif annual_growth >= 15:
            a_score = 0.5
        elif annual_growth >= 10:
            a_score = 0.3

        # ROE bonus (O'Neil wants 17%+)
        if fundamentals.roe and fundamentals.roe >= 17:
            a_score = min(1.0, a_score + 0.1)

    criteria["A_annual_eps"] = {
        "passed": a_score >= 0.8,
        "score": a_score,
        "annual_growth": annual_growth,
        "roe": fundamentals.roe,
        "description": "Annual EPS growth (target: 25%+ over 3-5 years, ROE 17%+)",
    }
    score += a_score * WEIGHTS["A_annual_eps"]

    # ========================================================================
    # N - NEW PRODUCTS, NEW MANAGEMENT, NEW PRICE HIGHS
    # ========================================================================
    # Stock should be near new highs, not bottoming out
    n_score = 0.0

    if technicals.pct_from_52wk_high is not None:
        pct_from_high = abs(technicals.pct_from_52wk_high)
        if pct_from_high <= 5:
            n_score = 1.0  # Near new high
        elif pct_from_high <= 10:
            n_score = 0.8
        elif pct_from_high <= 15:
            n_score = 0.6
        elif pct_from_high <= 25:
            n_score = 0.4
        else:
            n_score = 0.1

    criteria["N_new_highs"] = {
        "passed": n_score >= 0.6,
        "score": n_score,
        "pct_from_high": technicals.pct_from_52wk_high,
        "description": "Near new 52-week highs (within 15% preferred)",
    }
    score += n_score * WEIGHTS["N_new_highs"]

    # ========================================================================
    # S - SUPPLY AND DEMAND
    # ========================================================================
    # Tight float preferred, volume confirmation on up days
    s_score = 0.0

    # Volume analysis
    if technicals.volume_ratio > 1.5:
        s_score += 0.4  # Above average volume (demand)
    elif technicals.volume_ratio > 1.0:
        s_score += 0.2

    # Float/shares analysis (tighter supply = better)
    if fundamentals.float_shares and fundamentals.shares_outstanding:
        float_ratio = fundamentals.float_shares / fundamentals.shares_outstanding
        if float_ratio < 0.5:
            s_score += 0.3  # Tight float
        elif float_ratio < 0.7:
            s_score += 0.2
        else:
            s_score += 0.1
    else:
        s_score += 0.1  # Default small credit

    # Shares outstanding (prefer smaller, more nimble companies)
    if fundamentals.shares_outstanding:
        if fundamentals.shares_outstanding < 100_000_000:
            s_score += 0.3
        elif fundamentals.shares_outstanding < 500_000_000:
            s_score += 0.2
        else:
            s_score += 0.1

    s_score = min(1.0, s_score)

    criteria["S_supply_demand"] = {
        "passed": s_score >= 0.6,
        "score": s_score,
        "volume_ratio": technicals.volume_ratio,
        "description": "Supply/demand: tight float, volume confirmation",
    }
    score += s_score * WEIGHTS["S_supply_demand"]

    # ========================================================================
    # L - LEADER OR LAGGARD
    # ========================================================================
    # RS Rating 80+ (leader), 70+ acceptable, below 70 is laggard
    l_score = 0.0

    if technicals.rs_rating >= 90:
        l_score = 1.0
    elif technicals.rs_rating >= 80:
        l_score = 0.85
    elif technicals.rs_rating >= 70:
        l_score = 0.6
    elif technicals.rs_rating >= 60:
        l_score = 0.3
    else:
        l_score = 0.1

    criteria["L_leader"] = {
        "passed": l_score >= 0.85,
        "score": l_score,
        "rs_rating": technicals.rs_rating,
        "description": "Leader status (RS Rating 80+ preferred)",
    }
    score += l_score * WEIGHTS["L_leader"]

    # ========================================================================
    # I - INSTITUTIONAL SPONSORSHIP
    # ========================================================================
    # Look for increasing institutional ownership, quality fund holders
    i_score = 0.0

    if fundamentals.institutional_ownership_pct is not None:
        inst_pct = fundamentals.institutional_ownership_pct
        if 30 <= inst_pct <= 70:
            i_score = 1.0  # Sweet spot - enough interest but not overcrowded
        elif 20 <= inst_pct <= 80:
            i_score = 0.7
        elif inst_pct > 80:
            i_score = 0.4  # Over-owned
        else:
            i_score = 0.3
    else:
        i_score = 0.5  # No data - give neutral score

    criteria["I_institutional"] = {
        "passed": i_score >= 0.7,
        "score": i_score,
        "institutional_pct": fundamentals.institutional_ownership_pct,
        "description": "Institutional sponsorship (30-70% sweet spot)",
    }
    score += i_score * WEIGHTS["I_institutional"]

    # ========================================================================
    # M - MARKET DIRECTION
    # ========================================================================
    # Buy in uptrends, be cautious in corrections
    m_score = 1.0 if market_in_uptrend else 0.3

    criteria["M_market"] = {
        "passed": market_in_uptrend,
        "score": m_score,
        "market_uptrend": market_in_uptrend,
        "description": "Market direction (confirmed uptrend)",
    }
    score += m_score * WEIGHTS["M_market"]

    # ========================================================================
    # FINAL SCORING
    # ========================================================================
    # Determine letter grade
    if score >= 85:
        grade = "A"
    elif score >= 70:
        grade = "B"
    elif score >= 55:
        grade = "C"
    elif score >= 40:
        grade = "D"
    else:
        grade = "F"

    criteria_passed = sum(1 for c in criteria.values() if c["passed"])

    return {
        "score": round(score, 2),
        "grade": grade,
        "criteria": criteria,
        "criteria_passed": criteria_passed,
        "criteria_total": len(criteria),
    }


def check_market_uptrend(spy_prices) -> bool:
    """
    Simple market direction check using SPY.

    O'Neil's follow-through day methodology (simplified):
    - SPY above 50-day and 200-day MA = uptrend
    - SPY below both = downtrend
    - Mixed = uncertain (treat as cautious)
    """
    if spy_prices is None or len(spy_prices) < 200:
        return True  # Default to uptrend if no data

    import numpy as np

    close_col = "adjClose" if "adjClose" in spy_prices.columns else "close"
    closes = spy_prices[close_col].values
    current = closes[-1]
    sma_50 = float(np.mean(closes[-50:]))
    sma_200 = float(np.mean(closes[-200:]))

    return current > sma_50 and current > sma_200
