"""Delivery metrics: cycle time, lead time, deployment frequency."""

from __future__ import annotations

from datetime import datetime
from statistics import median

from team_analyzer.models import MergeRequestData


def _parse_dt(s: str | None) -> datetime | None:
    if not s:
        return None
    # Handle GitLab ISO format (with or without timezone)
    s = s.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def _days_between(a: str | None, b: str | None) -> float | None:
    da, db = _parse_dt(a), _parse_dt(b)
    if da is None or db is None:
        return None
    delta = (db - da).total_seconds() / 86400
    return max(delta, 0.0)


def cycle_time(mr: MergeRequestData) -> float | None:
    """Days from first commit to last approval (ready to merge)."""
    return _days_between(mr.first_commit_at, mr.approved_at)


def lead_time(mr: MergeRequestData) -> float | None:
    """Days from first commit to merge."""
    return _days_between(mr.first_commit_at, mr.merged_at)


def median_cycle_time(mrs: list[MergeRequestData]) -> float | None:
    values = [ct for mr in mrs if (ct := cycle_time(mr)) is not None]
    return round(median(values), 2) if values else None


def median_lead_time(mrs: list[MergeRequestData]) -> float | None:
    values = [lt for mr in mrs if (lt := lead_time(mr)) is not None]
    return round(median(values), 2) if values else None


def deployment_frequency(mrs: list[MergeRequestData], weeks: float) -> float:
    """Merged MRs per week."""
    if weeks <= 0:
        return 0.0
    return round(len(mrs) / weeks, 1)
