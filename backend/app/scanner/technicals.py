import pandas as pd
import numpy as np
import logging
from datetime import date, timedelta
from ..models.stock import TechnicalData
from ..services.tiingo import tiingo_client

logger = logging.getLogger(__name__)


async def compute_technicals(ticker: str) -> TechnicalData | None:
    """
    Compute all technical indicators for a stock.

    Calculates:
    - 50, 150, 200 day simple moving averages
    - 52 week high/low and percentage distances
    - Volume analysis (50-day avg, current ratio)
    - MA slope (200-day trending direction)
    - MA stacking (50 > 150 > 200)
    """
    try:
        # Fetch ~14 months of data to calculate 200 SMA properly
        start = date.today() - timedelta(days=400)
        df = await tiingo_client.get_daily_prices_df(ticker, start_date=start)

        if df.empty or len(df) < 200:
            return None

        # Use adjusted prices for accuracy
        close_col = "adjClose" if "adjClose" in df.columns else "close"
        vol_col = "adjVolume" if "adjVolume" in df.columns else "volume"

        closes = df[close_col].values
        volumes = df[vol_col].values
        current_price = float(closes[-1])
        current_volume = int(volumes[-1])

        # Simple Moving Averages
        sma_50 = float(np.mean(closes[-50:])) if len(closes) >= 50 else 0.0
        sma_150 = float(np.mean(closes[-150:])) if len(closes) >= 150 else 0.0
        sma_200 = float(np.mean(closes[-200:])) if len(closes) >= 200 else 0.0

        # 52-week high/low (approximately 252 trading days)
        period_252 = closes[-252:] if len(closes) >= 252 else closes
        high_52wk = float(np.max(period_252))
        low_52wk = float(np.min(period_252))

        pct_from_high = ((current_price - high_52wk) / high_52wk) * 100 if high_52wk > 0 else 0
        pct_from_low = ((current_price - low_52wk) / low_52wk) * 100 if low_52wk > 0 else 0

        # Volume analysis
        avg_vol_50 = float(np.mean(volumes[-50:])) if len(volumes) >= 50 else 0.0
        vol_ratio = current_volume / avg_vol_50 if avg_vol_50 > 0 else 0.0

        # 200 SMA slope - compare current 200 SMA to 200 SMA from 1 month ago (~21 trading days)
        sma_200_slope = 0.0
        if len(closes) >= 221:
            sma_200_1mo_ago = float(np.mean(closes[-221:-21]))
            if sma_200_1mo_ago > 0:
                sma_200_slope = ((sma_200 - sma_200_1mo_ago) / sma_200_1mo_ago) * 100

        return TechnicalData(
            ticker=ticker,
            current_price=current_price,
            sma_50=round(sma_50, 2),
            sma_150=round(sma_150, 2),
            sma_200=round(sma_200, 2),
            pct_from_52wk_high=round(pct_from_high, 2),
            pct_from_52wk_low=round(pct_from_low, 2),
            high_52wk=round(high_52wk, 2),
            low_52wk=round(low_52wk, 2),
            avg_volume_50d=round(avg_vol_50, 0),
            current_volume=current_volume,
            volume_ratio=round(vol_ratio, 2),
            rs_rating=0.0,  # Computed separately with market comparison
            sma_200_slope=round(sma_200_slope, 4),
            sma_50_above_150=sma_50 > sma_150,
            sma_150_above_200=sma_150 > sma_200,
            price_above_50=current_price > sma_50,
            price_above_150=current_price > sma_150,
            price_above_200=current_price > sma_200,
        )

    except Exception as e:
        logger.warning(f"Error computing technicals for {ticker}: {e}")
        return None


async def compute_rs_rating(
    ticker: str,
    stock_prices: pd.DataFrame,
    spy_prices: pd.DataFrame,
) -> float:
    """
    Compute IBD-style Relative Strength rating (1-99).

    Methodology:
    - Compare stock's performance over multiple timeframes to SPY
    - Weight recent performance more heavily:
        - 40% weight: 3-month performance
        - 20% weight: 6-month performance
        - 20% weight: 9-month performance
        - 20% weight: 12-month performance
    - Rank against all other stocks (done in ranking.py)
    - Here we compute the raw relative performance score
    """
    try:
        if stock_prices.empty or spy_prices.empty:
            return 0.0

        close_col = "adjClose" if "adjClose" in stock_prices.columns else "close"

        stock_closes = stock_prices[close_col].values
        spy_close_col = "adjClose" if "adjClose" in spy_prices.columns else "close"
        spy_closes = spy_prices[spy_close_col].values

        if len(stock_closes) < 252 or len(spy_closes) < 252:
            return 0.0

        # Calculate performance over timeframes
        def pct_change(prices, periods):
            if len(prices) <= periods:
                return 0.0
            return ((prices[-1] / prices[-periods]) - 1) * 100

        # Stock performance
        stock_3m = pct_change(stock_closes, 63)
        stock_6m = pct_change(stock_closes, 126)
        stock_9m = pct_change(stock_closes, 189)
        stock_12m = pct_change(stock_closes, 252)

        # SPY performance
        spy_3m = pct_change(spy_closes, 63)
        spy_6m = pct_change(spy_closes, 126)
        spy_9m = pct_change(spy_closes, 189)
        spy_12m = pct_change(spy_closes, 252)

        # Relative performance (stock vs SPY)
        rel_3m = stock_3m - spy_3m
        rel_6m = stock_6m - spy_6m
        rel_9m = stock_9m - spy_9m
        rel_12m = stock_12m - spy_12m

        # Weighted score (emphasize recent performance like O'Neil)
        raw_rs = (rel_3m * 0.40) + (rel_6m * 0.20) + (rel_9m * 0.20) + (rel_12m * 0.20)

        return round(raw_rs, 2)

    except Exception as e:
        logger.warning(f"Error computing RS for {ticker}: {e}")
        return 0.0


def rank_rs_ratings(raw_scores: dict[str, float]) -> dict[str, float]:
    """
    Convert raw RS scores to percentile ranks (1-99).

    This mimics IBD's RS Rating where 99 = top 1% of all stocks.
    """
    if not raw_scores:
        return {}

    tickers = list(raw_scores.keys())
    scores = [raw_scores[t] for t in tickers]

    # Percentile rank each score
    sorted_scores = sorted(scores)
    n = len(sorted_scores)

    rankings = {}
    for ticker, score in zip(tickers, scores):
        # Find percentile position
        rank_pos = sum(1 for s in sorted_scores if s <= score)
        percentile = (rank_pos / n) * 99
        rankings[ticker] = round(min(99, max(1, percentile)), 0)

    return rankings
