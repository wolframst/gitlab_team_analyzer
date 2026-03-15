"""JSON persistence for raw data and computed metrics.

Single-file storage: each update overwrites the previous data.
  data/raw.json      — raw MR data with period metadata
  data/metrics.json  — computed metrics
"""

from __future__ import annotations

import json
from pathlib import Path

from team_analyzer.models import MergeRequestData, TeamMetrics

DATA_DIR = Path("data")
RAW_PATH = DATA_DIR / "raw.json"
METRICS_PATH = DATA_DIR / "metrics.json"


def _ensure_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def save_raw(start: str, end: str, merge_requests: list[MergeRequestData]) -> Path:
    _ensure_dir()
    data = {
        "period_start": start,
        "period_end": end,
        "merge_requests": [mr.to_dict() for mr in merge_requests],
    }
    RAW_PATH.write_text(json.dumps(data, indent=2, default=str))
    return RAW_PATH


def load_raw() -> tuple[str, str, list[MergeRequestData]]:
    """Returns (start, end, merge_requests)."""
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"No raw data found: {RAW_PATH}. Run 'team-analyzer update' first.")
    data = json.loads(RAW_PATH.read_text())
    mrs = [MergeRequestData.from_dict(d) for d in data["merge_requests"]]
    return data["period_start"], data["period_end"], mrs


def save_metrics(start: str, end: str, metrics: TeamMetrics) -> Path:
    _ensure_dir()
    METRICS_PATH.write_text(json.dumps(metrics.to_dict(), indent=2, default=str))
    return METRICS_PATH


def load_metrics() -> TeamMetrics:
    if not METRICS_PATH.exists():
        raise FileNotFoundError(f"No metrics found: {METRICS_PATH}. Run 'team-analyzer update' first.")
    data = json.loads(METRICS_PATH.read_text())
    return TeamMetrics.from_dict(data)


def has_data() -> bool:
    return METRICS_PATH.exists()
