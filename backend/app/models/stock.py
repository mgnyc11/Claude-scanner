from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime


class StockMeta(BaseModel):
    ticker: str
    name: str
    exchange: str
    asset_type: str = ""
    market_cap: float = 0.0
    shares_outstanding: float = 0.0


class StockPrice(BaseModel):
    ticker: str
    date: date
    close: float
    high: float
    low: float
    open: float
    volume: int
    adj_close: float = 0.0
    adj_high: float = 0.0
    adj_low: float = 0.0
    adj_open: float = 0.0
    adj_volume: int = 0


class StockFundamentals(BaseModel):
    ticker: str
    # Earnings
    eps_quarterly_yoy_growth: Optional[float] = None  # C - Current quarterly EPS growth
    eps_annual_growth_5yr: Optional[float] = None  # A - Annual EPS growth rate
    eps_annual_growth_3yr: Optional[float] = None
    revenue_quarterly_yoy_growth: Optional[float] = None
    revenue_annual_growth: Optional[float] = None
    # Profitability
    roe: Optional[float] = None
    roa: Optional[float] = None
    profit_margin: Optional[float] = None
    # Valuation
    pe_ratio: Optional[float] = None
    peg_ratio: Optional[float] = None
    # Other
    debt_to_equity: Optional[float] = None
    institutional_ownership_pct: Optional[float] = None
    shares_outstanding: Optional[float] = None
    float_shares: Optional[float] = None


class TechnicalData(BaseModel):
    ticker: str
    # Price
    current_price: float = 0.0
    # Moving averages
    sma_50: float = 0.0
    sma_150: float = 0.0
    sma_200: float = 0.0
    # Relative position
    pct_from_52wk_high: float = 0.0
    pct_from_52wk_low: float = 0.0
    high_52wk: float = 0.0
    low_52wk: float = 0.0
    # Volume
    avg_volume_50d: float = 0.0
    current_volume: int = 0
    volume_ratio: float = 0.0  # current / avg
    # RS
    rs_rating: float = 0.0  # Relative strength vs S&P 500
    # Trend
    sma_200_slope: float = 0.0  # Is 200 MA trending up?
    sma_50_above_150: bool = False
    sma_150_above_200: bool = False
    price_above_50: bool = False
    price_above_150: bool = False
    price_above_200: bool = False


class PivotAnalysis(BaseModel):
    ticker: str
    pattern: str = ""  # "VCP", "cup_with_handle", "flat_base", "double_bottom", "high_tight_flag"
    pivot_price: float = 0.0
    current_distance_to_pivot_pct: float = 0.0  # negative = below pivot, positive = above
    base_depth_pct: float = 0.0
    base_length_days: int = 0
    volatility_contracting: bool = False
    is_actionable: bool = False  # Within buy range (0-5% above pivot)
    is_extended: bool = False  # >5% above pivot


class ScanResult(BaseModel):
    ticker: str
    name: str
    exchange: str
    scan_date: datetime

    # Price & Volume
    price: float
    volume: int
    avg_volume_50d: float
    market_cap: float

    # Fundamentals
    roe: Optional[float] = None
    eps_growth_quarterly: Optional[float] = None
    eps_growth_annual: Optional[float] = None
    revenue_growth: Optional[float] = None
    pe_ratio: Optional[float] = None
    profit_margin: Optional[float] = None
    debt_to_equity: Optional[float] = None

    # Technicals
    rs_rating: float = 0.0
    sma_50: float = 0.0
    sma_150: float = 0.0
    sma_200: float = 0.0
    pct_from_52wk_high: float = 0.0
    pct_from_52wk_low: float = 0.0

    # Scores
    canslim_score: float = 0.0  # 0-100
    minervini_score: float = 0.0  # 0-100
    pivot_score: float = 0.0  # 0-100
    composite_score: float = 0.0  # 0-100 weighted final rank

    # Classification
    pivot_pattern: str = ""
    pivot_price: float = 0.0
    distance_to_pivot_pct: float = 0.0
    category: str = "watchlist"  # "actionable" or "watchlist"
    rank: int = 0
