"""Quality metrics: incident tracking from incidents.yaml."""

from __future__ import annotations

from pathlib import Path
from collections import Counter

import yaml

from team_analyzer.models import Incident


def load_incidents(path: str | Path = "incidents.yaml") -> list[Incident]:
    """Load incidents from YAML file."""
    p = Path(path)
    if not p.exists():
        return []
    data = yaml.safe_load(p.read_text()) or {}
    raw = data.get("incidents", [])
    if not raw:
        return []
    return [Incident.from_dict(i) for i in raw]


def save_incidents(incidents: list[Incident], path: str | Path = "incidents.yaml") -> None:
    """Save incidents to YAML file."""
    data = {"incidents": [i.to_dict() for i in incidents]}
    Path(path).write_text(yaml.dump(data, default_flow_style=False, sort_keys=False))


def filter_incidents(
    incidents: list[Incident],
    start: str,
    end: str,
) -> list[Incident]:
    """Filter incidents within [start, end] date range."""
    return [i for i in incidents if start <= i.date <= end]


def count_by_severity(incidents: list[Incident]) -> dict[str, int]:
    """Count incidents by severity level."""
    counts = Counter(i.severity for i in incidents)
    # Ensure all levels present
    return {level: counts.get(level, 0) for level in ["A", "B", "C", "D"]}
