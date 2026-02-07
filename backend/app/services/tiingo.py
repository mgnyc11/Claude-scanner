import httpx
import pandas as pd
from datetime import date, timedelta
from typing import Optional
from ..config import settings


class TiingoClient:
    """Client for Tiingo API - handles all data fetching."""

    def __init__(self):
        self.api_key = settings.tiingo_api_key
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Token {self.api_key}",
        }
        self.base_url = settings.tiingo_base_url
        self.client = httpx.AsyncClient(headers=self.headers, timeout=30.0)

    async def close(self):
        await self.client.aclose()

    async def get_supported_tickers(self) -> pd.DataFrame:
        """Fetch the full list of supported tickers with metadata.
        Returns DataFrame with columns: ticker, exchange, assetType, priceCurrency, etc.
        """
        url = f"{self.base_url}/tiingo/utilities/search"
        # Tiingo provides a CSV of all supported tickers
        csv_url = "https://apimedia.tiingo.com/docs/tiingo/daily/supported_tickers.zip"
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.get(csv_url)
            resp.raise_for_status()

        import io
        import zipfile

        with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
            csv_name = z.namelist()[0]
            with z.open(csv_name) as f:
                df = pd.read_csv(f)
        return df

    async def get_ticker_metadata(self, ticker: str) -> dict:
        """Fetch metadata for a single ticker."""
        url = f"{self.base_url}/tiingo/daily/{ticker}"
        resp = await self.client.get(url)
        resp.raise_for_status()
        return resp.json()

    async def get_daily_prices(
        self,
        ticker: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> list[dict]:
        """Fetch daily price history for a ticker."""
        if start_date is None:
            start_date = date.today() - timedelta(days=400)  # ~1.5 years for 200 SMA
        if end_date is None:
            end_date = date.today()

        url = f"{self.base_url}/tiingo/daily/{ticker}/prices"
        params = {
            "startDate": start_date.isoformat(),
            "endDate": end_date.isoformat(),
        }
        resp = await self.client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()

    async def get_daily_prices_df(
        self,
        ticker: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> pd.DataFrame:
        """Fetch daily prices and return as DataFrame."""
        data = await self.get_daily_prices(ticker, start_date, end_date)
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        df["date"] = pd.to_datetime(df["date"]).dt.date
        df = df.sort_values("date").reset_index(drop=True)
        return df

    async def get_fundamentals_definitions(self, ticker: str) -> list[dict]:
        """Fetch fundamental data definitions for a ticker."""
        url = f"{self.base_url}/tiingo/fundamentals/{ticker}/definitions"
        resp = await self.client.get(url)
        resp.raise_for_status()
        return resp.json()

    async def get_fundamentals_daily(self, ticker: str) -> list[dict]:
        """Fetch daily fundamental metrics (marketCap, PE, etc.)."""
        url = f"{self.base_url}/tiingo/fundamentals/{ticker}/daily"
        resp = await self.client.get(url)
        resp.raise_for_status()
        return resp.json()

    async def get_fundamentals_statements(
        self, ticker: str, start_date: Optional[date] = None
    ) -> list[dict]:
        """Fetch financial statements (income, balance sheet, cash flow)."""
        url = f"{self.base_url}/tiingo/fundamentals/{ticker}/statements"
        params = {}
        if start_date:
            params["startDate"] = start_date.isoformat()
        resp = await self.client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()

    async def get_iex_price(self, tickers: list[str]) -> list[dict]:
        """Fetch latest IEX price data for multiple tickers."""
        url = f"{self.base_url}/iex"
        ticker_str = ",".join(tickers)
        params = {"tickers": ticker_str}
        resp = await self.client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()

    async def get_sp500_prices(
        self, start_date: Optional[date] = None, end_date: Optional[date] = None
    ) -> pd.DataFrame:
        """Fetch S&P 500 (SPY) prices for RS calculation."""
        return await self.get_daily_prices_df("SPY", start_date, end_date)


tiingo_client = TiingoClient()
