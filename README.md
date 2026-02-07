# Stock Market Scanner

A CANSLIM + Minervini methodology stock scanner that identifies top growth stocks near actionable buy points.

## How It Works

Every morning at 8:00 AM Eastern, the scanner runs a full pipeline:

1. **Universe Filter** - All NYSE/NASDAQ common stocks (excludes ETFs, REITs, mutual funds)
2. **Price & Cap Filter** - Only stocks above $10 with >$1B market cap
3. **200 DMA Filter** - Must be trading above the 200-day moving average
4. **Technical Analysis** - Computes 50/150/200 SMAs, RS ratings, volume analysis
5. **CANSLIM Scoring** - Evaluates William O'Neil's 7 CANSLIM criteria
6. **Minervini Trend Template** - Checks all 9 Stage 2 uptrend criteria
7. **Pivot Detection** - Identifies VCP, cup-with-handle, flat base, double bottom, high tight flag patterns
8. **Composite Ranking** - Weights fundamentals (35%), trend (30%), pivot (25%), RS (10%)
9. **Classification** - Top 30 stocks split into Actionable (near pivot) and Watchlist (extended)

## Tech Stack

- **Backend**: Python, FastAPI, APScheduler
- **Frontend**: React (Vite)
- **Data**: Tiingo API
- **Database**: SQLite (via SQLAlchemy)

## Setup

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure API Key

```bash
cp .env.example .env
# Edit .env and add your Tiingo API key
```

### 3. Run Backend

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

The dashboard runs at `http://localhost:3000` and proxies API calls to the backend.

## Deploy to Google Cloud Run

One script sets up everything: Cloud Run, Cloud Storage, and Cloud Scheduler.

### Prerequisites

- [Google Cloud SDK](https://cloud.google.com/sdk/install) installed and authenticated (`gcloud auth login`)
- A GCP project (create one at [console.cloud.google.com](https://console.cloud.google.com))
- Your Tiingo API key

### Deploy

```bash
# Option A: Interactive (prompts for project ID and API key)
./deploy.sh

# Option B: Environment variables
GCP_PROJECT_ID=my-project TIINGO_API_KEY=your_key ./deploy.sh
```

The script will:
1. Enable Cloud Build, Cloud Run, Storage, and Scheduler APIs
2. Create a GCS bucket for persisting scan results
3. Build a Docker image (React frontend + Python backend)
4. Deploy to Cloud Run (2 GB memory, 15 min timeout)
5. Create a Cloud Scheduler job for **8:00 AM ET, Mon-Fri**

After deployment, you'll get a URL like `https://stock-scanner-xxxxx-ue.a.run.app`.

### Architecture on Cloud Run

| Component | Local | Cloud Run |
|-----------|-------|-----------|
| Scheduler | APScheduler (in-process) | Cloud Scheduler (HTTP cron) |
| Storage | In-memory | Google Cloud Storage (JSON) |
| Frontend | Vite dev server | Built static files served by FastAPI |

### Estimated Cost

- **Cloud Run**: ~$0-5/month (scales to zero, only charges during scans + requests)
- **Cloud Storage**: < $0.01/month (a few KB of JSON per day)
- **Cloud Scheduler**: Free (up to 3 jobs free)

### Redeploy After Changes

```bash
gcloud builds submit --tag gcr.io/YOUR_PROJECT/stock-scanner .
gcloud run deploy stock-scanner --image gcr.io/YOUR_PROJECT/stock-scanner --region us-east1
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/scan/results` | GET | Latest scan results (actionable + watchlist) |
| `/api/scan/actionable` | GET | Stocks near buy pivots |
| `/api/scan/watchlist` | GET | Stocks with good fundamentals but extended |
| `/api/scan/stock/{ticker}` | GET | Detailed data for a specific stock |
| `/api/scan/run` | POST | Trigger a manual scan |
| `/api/health` | GET | Health check |

## Methodology

### CANSLIM (William O'Neil)

| Factor | Criteria | Weight |
|--------|----------|--------|
| **C** | Current quarterly EPS growth 25%+ YoY | 20% |
| **A** | Annual EPS growth 25%+ (3-5 year) | 18% |
| **N** | Near new 52-week highs | 12% |
| **S** | Supply/demand (tight float, volume) | 12% |
| **L** | Leader (RS Rating 80+) | 15% |
| **I** | Institutional sponsorship quality | 10% |
| **M** | Market direction (uptrend) | 13% |

### Minervini Trend Template

All 9 criteria must be met for a perfect Minervini score:

1. Price > 150-day MA
2. Price > 200-day MA
3. 150-day MA > 200-day MA
4. 200-day MA trending up (1+ month)
5. 50-day MA > 150-day and 200-day MA
6. Price > 50-day MA
7. Price 25%+ above 52-week low
8. Price within 25% of 52-week high
9. RS Rating > 70

### Chart Patterns Detected

- **VCP** (Volatility Contraction Pattern) - Contracting price ranges with volume dry-up
- **Cup with Handle** - U-shaped base with small pullback handle
- **Flat Base** - Tight sideways consolidation (<15%) after prior advance
- **Double Bottom** - W-shaped base with similar lows
- **High Tight Flag** - 100%+ advance followed by 10-25% consolidation

### Stock Classification

- **Actionable**: Near a buy pivot (within -2% to +5%), passes Minervini trend template, composite score >= 50
- **Watchlist**: Good fundamentals and trend but extended from pivot or still building base
