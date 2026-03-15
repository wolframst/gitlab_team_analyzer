"""Tests for report generation."""

import json
from pathlib import Path

from team_analyzer.models import TeamMetrics, IndividualMetrics
from team_analyzer.reports.export import export_json, export_csv
from team_analyzer.reports.html_report import generate_html


def _make_metrics() -> TeamMetrics:
    return TeamMetrics(
        period_start="2026-03-01",
        period_end="2026-03-14",
        weeks=2.0,
        review_turnaround_days=0.8,
        incidents={"A": 0, "B": 0, "C": 1, "D": 2},
        individual=[
            IndividualMetrics(
                author="alice",
                cycle_time_days=1.5,
                lead_time_days=2.0,
                deployment_frequency=5.0,
                pr_size_median_lines=90.0,
                pr_size_median_files=4.0,
                lines_of_code=500,
                adjusted_lines_of_code=450,
                merge_request_count=10,
            ),
            IndividualMetrics(
                author="bob",
                cycle_time_days=3.0,
                lead_time_days=4.5,
                deployment_frequency=3.0,
                pr_size_median_lines=250.0,
                pr_size_median_files=8.0,
                lines_of_code=1200,
                adjusted_lines_of_code=800,
                merge_request_count=6,
            ),
        ],
    )


def test_export_json(tmp_path):
    metrics = _make_metrics()
    path = export_json(metrics, tmp_path)
    assert path.exists()
    data = json.loads(path.read_text())
    assert data["period_start"] == "2026-03-01"
    assert len(data["individual"]) == 2


def test_export_csv(tmp_path):
    metrics = _make_metrics()
    path = export_csv(metrics, tmp_path)
    assert path.exists()
    lines = path.read_text().splitlines()
    assert len(lines) == 3  # header + 2 rows
    assert "alice" in lines[1]


def test_html_report(tmp_path):
    metrics = _make_metrics()
    path = generate_html(metrics, tmp_path)
    assert path.exists()
    html = path.read_text()
    assert "alice" in html
    assert "bob" in html
    assert "Chart.js" in html or "chart.js" in html
