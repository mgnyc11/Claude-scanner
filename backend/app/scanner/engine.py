"""
Scanner Engine - Main Orchestrator
====================================

Coordinates the full scan pipeline:
1. Build stock universe (NYSE/NASDAQ common stocks)
2. Apply price & market cap filters
3. Fetch technical data and compute indicators
4. Compute RS ratings relative to S&P 500
5. Fetch fundamentals and evaluate CANSLIM
6. Evaluate Minervini Trend Template
7. Detect chart patterns / pivot points
8. Score, rank, and classify top 30 stocks
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from datetime import date, datetime, timedelta

from ..config import settings
from ..services.tiingo import tiingo_client
from ..models.stock import StockFundamentals, TechnicalData, ScanResult
from .universe import get_stock_universe, apply_price_and_cap_filter, apply_market_cap_filter
from .technicals import compute_technicals, compute_rs_rating, rank_rs_ratings
from .canslim import evaluate_canslim, check_market_uptrend
from .minervini import evaluate_minervini
from .pivot_detect import detect_patterns
from .ranking import build_scan_result, rank_and_select_top

logger = logging.getLogger(__name__)

# Store latest scan results in memory (persisted to GCS on Cloud Run)
_latest_results: list[ScanResult] = []
_last_scan_time: datetime | None = None
_loaded_from_gcs: bool = False


def get_latest_results() -> list[ScanResult]:
    global _loaded_from_gcs
    # On Cloud Run, load from GCS if memory is empty (fresh container)
    if not _latest_results and not _loaded_from_gcs and settings.is_cloud:
        _load_from_gcs()
    return _latest_results


def get_last_scan_time() -> datetime | None:
    global _loaded_from_gcs
    if _last_scan_time is None and not _loaded_from_gcs and settings.is_cloud:
        _load_from_gcs()
    return _last_scan_time


def _load_from_gcs():
    """Load cached results from GCS on cold start."""
    global _latest_results, _last_scan_time, _loaded_from_gcs
    _loaded_from_gcs = True
    try:
        from ..services.storage import load_results_from_gcs
        _latest_results, _last_scan_time = load_results_from_gcs()
    except Exception as e:
        logger.warning(f"Could not load from GCS: {e}")


async def run_full_scan() -> list[ScanResult]:
    """
    Execute the complete stock scanning pipeline.

    This is the main entry point called by the scheduler each morning.
    """
    global _latest_results, _last_scan_time

    logger.info("=" * 60)
    logger.info("STARTING FULL STOCK SCAN")
    logger.info(f"Time: {datetime.now()}")
    logger.info("=" * 60)

    try:
        # Step 1: Get stock universe
        logger.info("Step 1: Building stock universe...")
        universe_df = await get_stock_universe()
        tickers = universe_df["ticker"].str.upper().tolist()
        logger.info(f"Universe: {len(tickers)} tickers")

        # Build a name lookup
        name_lookup = {}
        exchange_lookup = {}
        if "name" in universe_df.columns:
            for _, row in universe_df.iterrows():
                t = str(row["ticker"]).upper()
                name_lookup[t] = str(row.get("name", t))
                exchange_lookup[t] = str(row.get("exchange", ""))

        # Step 2: Price filter using IEX endpoint
        logger.info("Step 2: Applying price filter...")
        price_data = await apply_price_and_cap_filter(tickers)
        price_lookup = {d["ticker"]: d for d in price_data}
        filtered_tickers = list(price_lookup.keys())
        logger.info(f"After price filter: {len(filtered_tickers)} tickers")

        # Step 3: Market cap filter
        logger.info("Step 3: Applying market cap filter...")
        market_caps = await apply_market_cap_filter(filtered_tickers)
        cap_tickers = list(market_caps.keys())
        logger.info(f"After market cap filter: {len(cap_tickers)} tickers")

        # Step 4: Fetch SPY data for RS calculation and market direction
        logger.info("Step 4: Fetching SPY benchmark data...")
        start_date = date.today() - timedelta(days=400)
        spy_prices = await tiingo_client.get_daily_prices_df("SPY", start_date=start_date)
        market_uptrend = check_market_uptrend(spy_prices)
        logger.info(f"Market uptrend: {market_uptrend}")

        # Step 5: Compute technicals for all candidates (with concurrency limit)
        logger.info("Step 5: Computing technical indicators...")
        semaphore = asyncio.Semaphore(10)  # Limit concurrent API calls

        async def fetch_tech(ticker):
            async with semaphore:
                return ticker, await compute_technicals(ticker)

        tech_tasks = [fetch_tech(t) for t in cap_tickers]
        tech_results = await asyncio.gather(*tech_tasks, return_exceptions=True)

        technicals: dict[str, TechnicalData] = {}
        for result in tech_results:
            if isinstance(result, Exception):
                continue
            ticker, tech = result
            if tech and tech.price_above_200:  # Must be above 200 MA
                technicals[ticker] = tech

        above_200_tickers = list(technicals.keys())
        logger.info(f"Above 200 MA: {len(above_200_tickers)} stocks")

        # Step 6: Compute RS ratings
        logger.info("Step 6: Computing relative strength ratings...")
        raw_rs_scores = {}
        for ticker in above_200_tickers:
            try:
                stock_prices = await tiingo_client.get_daily_prices_df(
                    ticker, start_date=start_date
                )
                raw_rs = await compute_rs_rating(ticker, stock_prices, spy_prices)
                raw_rs_scores[ticker] = raw_rs
            except Exception as e:
                logger.debug(f"RS error for {ticker}: {e}")

        rs_ratings = rank_rs_ratings(raw_rs_scores)
        for ticker in above_200_tickers:
            if ticker in rs_ratings:
                technicals[ticker].rs_rating = rs_ratings[ticker]

        # Step 7: Fetch fundamentals
        logger.info("Step 7: Fetching fundamental data...")

        async def fetch_fundamentals(ticker):
            async with semaphore:
                return ticker, await _get_fundamentals(ticker)

        fund_tasks = [fetch_fundamentals(t) for t in above_200_tickers]
        fund_results = await asyncio.gather(*fund_tasks, return_exceptions=True)

        fundamentals: dict[str, StockFundamentals] = {}
        for result in fund_results:
            if isinstance(result, Exception):
                continue
            ticker, fund = result
            if fund:
                fundamentals[ticker] = fund

        # Step 8: Fetch price history for pivot detection
        logger.info("Step 8: Detecting chart patterns and pivots...")

        async def fetch_pivot(ticker):
            async with semaphore:
                try:
                    df = await tiingo_client.get_daily_prices_df(
                        ticker, start_date=start_date
                    )
                    if df.empty or len(df) < 60:
                        return ticker, None

                    close_col = "adjClose" if "adjClose" in df.columns else "close"
                    high_col = "adjHigh" if "adjHigh" in df.columns else "high"
                    low_col = "adjLow" if "adjLow" in df.columns else "low"
                    vol_col = "adjVolume" if "adjVolume" in df.columns else "volume"

                    pivot = detect_patterns(
                        closes=df[close_col].values.astype(float),
                        highs=df[high_col].values.astype(float),
                        lows=df[low_col].values.astype(float),
                        volumes=df[vol_col].values.astype(float),
                    )
                    if pivot:
                        pivot.ticker = ticker
                    return ticker, pivot
                except Exception as e:
                    logger.debug(f"Pivot error for {ticker}: {e}")
                    return ticker, None

        pivot_tasks = [fetch_pivot(t) for t in above_200_tickers]
        pivot_results = await asyncio.gather(*pivot_tasks, return_exceptions=True)

        pivots = {}
        for result in pivot_results:
            if isinstance(result, Exception):
                continue
            ticker, pivot = result
            if pivot:
                pivots[ticker] = pivot

        # Step 9: Evaluate CANSLIM + Minervini + Build scan results
        logger.info("Step 9: Evaluating CANSLIM and Minervini criteria...")
        all_results: list[ScanResult] = []

        for ticker in above_200_tickers:
            tech = technicals.get(ticker)
            if not tech:
                continue

            fund = fundamentals.get(ticker, StockFundamentals(ticker=ticker))
            pivot = pivots.get(ticker)

            canslim_result = evaluate_canslim(fund, tech, market_uptrend)
            minervini_result = evaluate_minervini(tech)

            price_info = price_lookup.get(ticker, {})
            price = price_info.get("price", tech.current_price)
            volume = price_info.get("volume", tech.current_volume)

            scan_result = build_scan_result(
                ticker=ticker,
                name=name_lookup.get(ticker, ticker),
                exchange=exchange_lookup.get(ticker, ""),
                price=price,
                volume=volume,
                market_cap=market_caps.get(ticker, 0),
                technicals=tech,
                fundamentals=fund,
                canslim_result=canslim_result,
                minervini_result=minervini_result,
                pivot=pivot,
                rs_rating=tech.rs_rating,
            )
            all_results.append(scan_result)

        # Step 10: Rank and select top stocks
        logger.info(f"Step 10: Ranking {len(all_results)} candidates...")
        top_results = rank_and_select_top(all_results, settings.top_stocks_limit)

        _latest_results = top_results
        _last_scan_time = datetime.now()

        # Persist to GCS on Cloud Run
        if settings.is_cloud:
            try:
                from ..services.storage import save_results_to_gcs
                save_results_to_gcs(top_results, _last_scan_time)
            except Exception as e:
                logger.error(f"Failed to persist to GCS: {e}")

        actionable = [r for r in top_results if r.category == "actionable"]
        watchlist = [r for r in top_results if r.category == "watchlist"]

        logger.info("=" * 60)
        logger.info("SCAN COMPLETE")
        logger.info(f"Total candidates analyzed: {len(all_results)}")
        logger.info(f"Top {len(top_results)} selected")
        logger.info(f"  Actionable: {len(actionable)}")
        logger.info(f"  Watchlist: {len(watchlist)}")
        logger.info("=" * 60)

        return top_results

    except Exception as e:
        logger.error(f"Scan failed: {e}", exc_info=True)
        raise


async def _get_fundamentals(ticker: str) -> StockFundamentals | None:
    """Fetch and parse fundamental data from Tiingo."""
    try:
        # Get daily fundamentals (PE, marketCap)
        daily_fund = await tiingo_client.get_fundamentals_daily(ticker)

        # Get financial statements
        start = date.today() - timedelta(days=365 * 6)  # 6 years for growth calcs
        statements = await tiingo_client.get_fundamentals_statements(ticker, start_date=start)

        fund = StockFundamentals(ticker=ticker)

        # Parse daily fundamentals
        if daily_fund:
            latest = daily_fund[-1]
            fund.pe_ratio = latest.get("peRatio")
            fund.shares_outstanding = latest.get("sharesBasic")

        # Parse statements for earnings growth
        if statements:
            _parse_earnings_growth(statements, fund)

        return fund

    except Exception as e:
        logger.debug(f"Fundamentals fetch error for {ticker}: {e}")
        return StockFundamentals(ticker=ticker)


def _parse_earnings_growth(statements: list[dict], fund: StockFundamentals):
    """Parse financial statements to compute earnings and revenue growth rates."""
    try:
        # Extract quarterly income statements
        quarterly_income = []
        annual_income = []

        for stmt in statements:
            stat_code = stmt.get("statementType", {})
            if isinstance(stat_code, dict):
                continue

            quarter = stmt.get("quarter", 0)
            year = stmt.get("year", 0)
            data_code = stmt.get("dataCode", "")

            # Look for overview/income data
            if "overview" in str(data_code).lower() or "income" in str(data_code).lower():
                continue

            # Try to extract from nested data
            for item in statements:
                if not isinstance(item, dict):
                    continue

                data = item.get("statementData", {})
                if not data:
                    continue

                income = data.get("incomeStatement", [])
                overview = data.get("overview", [])

                # Get EPS from income statement
                for entry in income:
                    if entry.get("dataCode") == "epsBasic":
                        quarterly_income.append(
                            {
                                "date": item.get("date", ""),
                                "quarter": item.get("quarter"),
                                "year": item.get("year"),
                                "eps": entry.get("value"),
                            }
                        )

                # Get revenue
                for entry in overview:
                    if entry.get("dataCode") == "revenue":
                        pass  # Could extract revenue growth

                # Get ROE from overview
                for entry in overview:
                    if entry.get("dataCode") == "roe":
                        fund.roe = entry.get("value")
                    if entry.get("dataCode") == "profitMargin":
                        fund.profit_margin = entry.get("value")
                    if entry.get("dataCode") == "debtEquity":
                        fund.debt_to_equity = entry.get("value")

        # Compute quarterly YoY EPS growth from the last two same-quarter entries
        if len(quarterly_income) >= 5:
            quarterly_income.sort(key=lambda x: x.get("date", ""), reverse=True)
            latest_q = quarterly_income[0]
            # Find same quarter last year
            for q in quarterly_income[1:]:
                if q.get("quarter") == latest_q.get("quarter") and q.get("year") != latest_q.get("year"):
                    if q["eps"] and latest_q["eps"] and q["eps"] != 0:
                        fund.eps_quarterly_yoy_growth = (
                            (latest_q["eps"] - q["eps"]) / abs(q["eps"]) * 100
                        )
                    break

        # Compute annual EPS growth (simplified - use available data points)
        annual_eps = {}
        for q in quarterly_income:
            year = q.get("year")
            eps = q.get("eps")
            if year and eps is not None:
                if year not in annual_eps:
                    annual_eps[year] = 0
                annual_eps[year] += eps

        if len(annual_eps) >= 4:
            years = sorted(annual_eps.keys())
            recent = annual_eps[years[-1]]
            older = annual_eps[years[-4]]
            if older != 0:
                fund.eps_annual_growth_3yr = ((recent / abs(older)) ** (1 / 3) - 1) * 100

        if len(annual_eps) >= 6:
            years = sorted(annual_eps.keys())
            recent = annual_eps[years[-1]]
            oldest = annual_eps[years[-6]]
            if oldest != 0:
                fund.eps_annual_growth_5yr = ((recent / abs(oldest)) ** (1 / 5) - 1) * 100

    except Exception as e:
        logger.debug(f"Error parsing earnings growth: {e}")
