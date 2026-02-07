from fastapi import APIRouter, HTTPException, BackgroundTasks
from ..scanner.engine import run_full_scan, get_latest_results, get_last_scan_time

router = APIRouter()


@router.get("/api/scan/results")
async def get_scan_results():
    """Get the latest scan results."""
    results = get_latest_results()
    last_scan = get_last_scan_time()

    actionable = [r.model_dump() for r in results if r.category == "actionable"]
    watchlist = [r.model_dump() for r in results if r.category == "watchlist"]

    return {
        "last_scan": last_scan.isoformat() if last_scan else None,
        "total_stocks": len(results),
        "actionable_count": len(actionable),
        "watchlist_count": len(watchlist),
        "actionable": actionable,
        "watchlist": watchlist,
    }


@router.get("/api/scan/actionable")
async def get_actionable():
    """Get only actionable stocks (near pivot, buy zone)."""
    results = get_latest_results()
    actionable = [r.model_dump() for r in results if r.category == "actionable"]
    return {"count": len(actionable), "stocks": actionable}


@router.get("/api/scan/watchlist")
async def get_watchlist():
    """Get watchlist stocks (good fundamentals but extended)."""
    results = get_latest_results()
    watchlist = [r.model_dump() for r in results if r.category == "watchlist"]
    return {"count": len(watchlist), "stocks": watchlist}


@router.get("/api/scan/stock/{ticker}")
async def get_stock_detail(ticker: str):
    """Get detailed scan data for a specific stock."""
    results = get_latest_results()
    for r in results:
        if r.ticker.upper() == ticker.upper():
            return r.model_dump()
    raise HTTPException(status_code=404, detail=f"Stock {ticker} not found in latest scan")


@router.post("/api/scan/run")
async def trigger_scan(background_tasks: BackgroundTasks):
    """Manually trigger a new scan (runs in background)."""
    background_tasks.add_task(run_full_scan)
    return {"status": "Scan started", "message": "Results will be available at /api/scan/results"}


@router.get("/api/health")
async def health_check():
    """Health check endpoint."""
    last_scan = get_last_scan_time()
    return {
        "status": "healthy",
        "last_scan": last_scan.isoformat() if last_scan else None,
        "results_count": len(get_latest_results()),
    }
