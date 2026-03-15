"""Data models for merge requests, metrics, and incidents."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any


@dataclass
class MergeRequestData:
    """Raw data collected for a single merge request."""
    iid: int
    project_id: int
    title: str
    author: str
    state: str
    created_at: str
    merged_at: str | None
    # Diff stats
    additions: int = 0
    deletions: int = 0
    changed_files: int = 0
    # Per-file breakdown (for fixture exclusion)
    file_stats: list[dict[str, Any]] = field(default_factory=list)
    # First commit timestamp
    first_commit_at: str | None = None
    # Last approval timestamp (= "ready to merge")
    approved_at: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> MergeRequestData:
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class IndividualMetrics:
    """Computed metrics for one person in a period."""
    author: str
    cycle_time_days: float | None = None
    lead_time_days: float | None = None
    deployment_frequency: float = 0.0  # merged MRs per week
    pr_size_median_lines: float = 0.0
    pr_size_median_files: float = 0.0
    lines_of_code: int = 0
    adjusted_lines_of_code: int = 0
    merge_request_count: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> IndividualMetrics:
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class TeamMetrics:
    """Computed team-level metrics for a period."""
    period_start: str
    period_end: str
    weeks: float
    review_turnaround_days: float | None = None
    incidents: dict[str, int] = field(default_factory=dict)  # severity -> count
    individual: list[IndividualMetrics] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> TeamMetrics:
        individuals = [IndividualMetrics.from_dict(i) for i in d.pop("individual", [])]
        fields = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        fields["individual"] = individuals
        return cls(**fields)


@dataclass
class Incident:
    """A single production incident."""
    date: str
    severity: str  # A, B, C, D
    description: str
    caused_by_us: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> Incident:
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
