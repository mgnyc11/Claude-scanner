import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    tiingo_api_key: str = os.getenv("TIINGO_API_KEY", "")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./scanner.db")

    # Deployment: "local" or "cloud" (Cloud Run)
    deploy_env: str = os.getenv("DEPLOY_ENV", "local")

    # GCS bucket for persisting scan results on Cloud Run
    gcs_bucket: str = os.getenv("GCS_BUCKET", "stock-scanner-data")

    # Scanner parameters
    scan_hour: int = int(os.getenv("SCAN_HOUR", "8"))
    scan_minute: int = int(os.getenv("SCAN_MINUTE", "0"))
    scan_timezone: str = os.getenv("SCAN_TIMEZONE", "US/Eastern")

    # Filtering thresholds
    top_stocks_limit: int = int(os.getenv("TOP_STOCKS_LIMIT", "30"))
    min_price: float = float(os.getenv("MIN_PRICE", "10.0"))
    min_market_cap: float = float(os.getenv("MIN_MARKET_CAP", "1000000000"))

    # Tiingo API base URLs
    tiingo_base_url: str = "https://api.tiingo.com"
    tiingo_eod_url: str = "https://api.tiingo.com/tiingo/daily"
    tiingo_fundamentals_url: str = "https://api.tiingo.com/tiingo/fundamentals"
    tiingo_iex_url: str = "https://api.tiingo.com/iex"

    @property
    def is_cloud(self) -> bool:
        return self.deploy_env == "cloud"

    class Config:
        env_file = ".env"


settings = Settings()
