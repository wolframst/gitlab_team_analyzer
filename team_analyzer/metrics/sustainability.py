"""Sustainability metrics: PR size, lines of code, adjusted LOC, review turnaround."""

from __future__ import annotations

from datetime import datetime
from statistics import median, quantiles

from team_analyzer.models import MergeRequestData


def _parse_dt(s: str | None) -> datetime | None:
    if not s:
        return None
    s = s.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def pr_size(mr: MergeRequestData) -> int:
    """Total additions + deletions (excluding fixtures, already filtered)."""
    return mr.additions + mr.deletions


def pr_files(mr: MergeRequestData) -> int:
    return mr.changed_files


def median_pr_size(mrs: list[MergeRequestData]) -> float:
    sizes = [pr_size(mr) for mr in mrs]
    return round(median(sizes), 1) if sizes else 0.0


def median_pr_files(mrs: list[MergeRequestData]) -> float:
    files = [pr_files(mr) for mr in mrs]
    return round(median(files), 1) if files else 0.0


def lines_of_code(mrs: list[MergeRequestData]) -> int:
    """Raw total additions + deletions across all MRs."""
    return sum(mr.additions + mr.deletions for mr in mrs)


def filter_outliers(mrs: list[MergeRequestData]) -> list[MergeRequestData]:
    """Return MRs with outlier PRs removed (IQR filter on size)."""
    if len(mrs) < 4:
        return list(mrs)

    sizes = [pr_size(mr) for mr in mrs]
    q1, _, q3 = quantiles(sizes, n=4)
    iqr = q3 - q1
    upper_fence = q3 + 1.5 * iqr

    return [mr for mr, size in zip(mrs, sizes) if size <= upper_fence]


def adjusted_lines_of_code(mrs: list[MergeRequestData]) -> int:
    """Lines of code after excluding outlier MRs using IQR filter."""
    return sum(mr.additions + mr.deletions for mr in filter_outliers(mrs))


def review_turnaround(mr: MergeRequestData) -> float | None:
    """Days from MR creation to merge."""
    created = _parse_dt(mr.created_at)
    merged = _parse_dt(mr.merged_at)
    if created is None or merged is None:
        return None
    return max((merged - created).total_seconds() / 86400, 0.0)


def median_review_turnaround(mrs: list[MergeRequestData]) -> float | None:
    values = [rt for mr in mrs if (rt := review_turnaround(mr)) is not None]
    return round(median(values), 2) if values else None
