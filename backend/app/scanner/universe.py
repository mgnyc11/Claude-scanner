import pandas as pd
import logging
from ..services.tiingo import tiingo_client
from ..config import settings

logger = logging.getLogger(__name__)

# Asset types and exchanges to exclude
EXCLUDED_ASSET_TYPES = {"ETF", "ETN", "Mutual Fund", "REIT", "Closed-End Fund"}
ALLOWED_EXCHANGES = {"NYSE", "NASDAQ", "NYSE ARCA", "NYSE MKT"}


async def get_stock_universe() -> pd.DataFrame:
    """
    Build the initial stock universe by filtering Tiingo's supported tickers.

    Filters applied:
    1. NYSE or NASDAQ exchange only
    2. Exclude ETFs, REITs, Mutual Funds, ETNs, Closed-End Funds
    3. Only common stocks (assetType = 'Stock')
    4. Active tickers only (endDate is null or in the future)

    Returns a DataFrame of ticker metadata for the filtered universe.
    """
    logger.info("Fetching supported tickers from Tiingo...")
    df = await tiingo_client.get_supported_tickers()

    logger.info(f"Total tickers from Tiingo: {len(df)}")

    # Normalize column names
    df.columns = df.columns.str.strip().str.lower()

    # Filter by exchange - NYSE and NASDAQ only
    if "exchange" in df.columns:
        df = df[df["exchange"].str.upper().isin(ALLOWED_EXCHANGES)]
        logger.info(f"After exchange filter (NYSE/NASDAQ): {len(df)}")

    # Filter by asset type - stocks only, exclude ETFs, REITs, Mutual Funds
    if "assettype" in df.columns:
        df = df[df["assettype"].str.strip() == "Stock"]
        logger.info(f"After asset type filter (Stock only): {len(df)}")

    # Filter active tickers only
    if "enddate" in df.columns:
        df["enddate"] = pd.to_datetime(df["enddate"], errors="coerce")
        active = df["enddate"].isna() | (df["enddate"] >= pd.Timestamp.now())
        df = df[active]
        logger.info(f"After active ticker filter: {len(df)}")

    # Filter by price currency - USD only
    if "pricecurrency" in df.columns:
        df = df[df["pricecurrency"].str.upper() == "USD"]
        logger.info(f"After USD currency filter: {len(df)}")

    df = df.reset_index(drop=True)
    logger.info(f"Final universe size: {len(df)}")

    return df


async def apply_price_and_cap_filter(
    tickers: list[str],
) -> list[dict]:
    """
    Filter tickers by minimum price and market cap using Tiingo daily fundamentals.

    Returns list of dicts with ticker, price, market_cap for qualifying stocks.
    """
    qualifying = []
    batch_size = 50

    for i in range(0, len(tickers), batch_size):
        batch = tickers[i : i + batch_size]
        try:
            iex_data = await tiingo_client.get_iex_price(batch)
            for item in iex_data:
                ticker = item.get("ticker", "")
                price = item.get("last") or item.get("tngoLast", 0) or 0
                if price < settings.min_price:
                    continue
                qualifying.append(
                    {
                        "ticker": ticker,
                        "price": price,
                        "volume": item.get("volume", 0),
                    }
                )
        except Exception as e:
            logger.warning(f"Error fetching IEX data for batch {i}: {e}")
            continue

    logger.info(
        f"After price filter (>${settings.min_price}): {len(qualifying)} stocks"
    )
    return qualifying


async def apply_market_cap_filter(tickers: list[str]) -> dict[str, float]:
    """
    Get market caps from Tiingo fundamentals and filter by minimum.

    Returns dict of ticker -> market_cap for qualifying stocks.
    """
    market_caps = {}

    for ticker in tickers:
        try:
            fund_data = await tiingo_client.get_fundamentals_daily(ticker)
            if fund_data:
                latest = fund_data[-1]
                market_cap = latest.get("marketCap", 0) or 0
                if market_cap >= settings.min_market_cap:
                    market_caps[ticker] = market_cap
        except Exception as e:
            logger.debug(f"No fundamental data for {ticker}: {e}")
            continue

    logger.info(
        f"After market cap filter (>${settings.min_market_cap / 1e9:.0f}B): "
        f"{len(market_caps)} stocks"
    )
    return market_caps
