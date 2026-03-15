"""CSV and JSON export."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from team_analyzer.models import TeamMetrics


def export_json(metrics: TeamMetrics, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "report.json"
    path.write_text(json.dumps(metrics.to_dict(), indent=2, default=str))
    return path


def export_csv(metrics: TeamMetrics, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "report.csv"

    fieldnames = [
        "author", "merge_request_count", "cycle_time_days", "lead_time_days",
        "deployment_frequency", "pr_size_median_lines", "pr_size_median_files",
        "lines_of_code", "adjusted_lines_of_code",
    ]

    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for ind in metrics.individual:
            writer.writerow({k: getattr(ind, k) for k in fieldnames})

    return path
