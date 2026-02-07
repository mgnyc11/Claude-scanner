"""
Google Cloud Storage persistence for scan results.

On Cloud Run, containers are stateless. This module saves and loads
scan results to/from a GCS bucket so data survives container restarts.
"""

import json
import logging
from datetime import datetime
from ..config import settings
from ..models.stock import ScanResult

logger = logging.getLogger(__name__)


def _get_gcs_client():
    """Lazy import to avoid requiring GCS locally."""
    from google.cloud import storage
    return storage.Client()


def _get_bucket():
    client = _get_gcs_client()
    return client.bucket(settings.gcs_bucket)


def save_results_to_gcs(results: list[ScanResult], scan_time: datetime):
    """Save scan results to GCS as JSON."""
    try:
        bucket = _get_bucket()

        payload = {
            "scan_time": scan_time.isoformat(),
            "results": [r.model_dump(mode="json") for r in results],
        }

        # Save as latest (always overwritten)
        blob = bucket.blob("scans/latest.json")
        blob.upload_from_string(
            json.dumps(payload, default=str),
            content_type="application/json",
        )

        # Also save a dated copy for history
        date_str = scan_time.strftime("%Y-%m-%d")
        history_blob = bucket.blob(f"scans/history/{date_str}.json")
        history_blob.upload_from_string(
            json.dumps(payload, default=str),
            content_type="application/json",
        )

        logger.info(f"Saved {len(results)} results to GCS bucket '{settings.gcs_bucket}'")

    except Exception as e:
        logger.error(f"Failed to save results to GCS: {e}")


def load_results_from_gcs() -> tuple[list[ScanResult], datetime | None]:
    """Load the latest scan results from GCS."""
    try:
        bucket = _get_bucket()
        blob = bucket.blob("scans/latest.json")

        if not blob.exists():
            logger.info("No previous scan results in GCS")
            return [], None

        data = json.loads(blob.download_as_text())
        scan_time = datetime.fromisoformat(data["scan_time"])
        results = [ScanResult(**r) for r in data["results"]]

        logger.info(f"Loaded {len(results)} results from GCS (scan: {scan_time})")
        return results, scan_time

    except Exception as e:
        logger.error(f"Failed to load results from GCS: {e}")
        return [], None
