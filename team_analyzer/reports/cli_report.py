"""Rich terminal tables with color-coded thresholds."""

from __future__ import annotations

from rich.console import Console
from rich.table import Table

from team_analyzer.config import THRESHOLDS, DEPLOY_FREQ_THRESHOLDS, INCIDENT_TARGETS
from team_analyzer.models import TeamMetrics, IndividualMetrics


def _color_lower_better(value: float | None, key: str) -> str:
    """Color for metrics where lower is better."""
    if value is None:
        return "[dim]—[/dim]"
    green_max, yellow_max = THRESHOLDS[key]
    v = f"{value:.1f}"
    if value <= green_max:
        return f"[green]{v}[/green]"
    elif value <= yellow_max:
        return f"[yellow]{v}[/yellow]"
    else:
        return f"[red]{v}[/red]"


def _color_deploy_freq(value: float) -> str:
    green_min, yellow_min = DEPLOY_FREQ_THRESHOLDS
    v = f"{value:.1f}"
    if value >= green_min:
        return f"[green]{v}[/green]"
    elif value >= yellow_min:
        return f"[yellow]{v}[/yellow]"
    else:
        return f"[red]{v}[/red]"


def print_report(metrics: TeamMetrics) -> None:
    console = Console()

    console.print(f"\n[bold]Team Metrics: {metrics.period_start} → {metrics.period_end}[/bold]")
    console.print(f"Period: {metrics.weeks:.1f} weeks\n")

    # Individual metrics table
    table = Table(title="Individual Metrics", show_lines=True)
    table.add_column("Author", style="bold")
    table.add_column("MRs", justify="right")
    table.add_column("Cycle Time\n(days)", justify="right")
    table.add_column("Lead Time\n(days)", justify="right")
    table.add_column("Deploy Freq\n(MRs/wk)", justify="right")
    table.add_column("PR Size\n(median lines)", justify="right")
    table.add_column("PR Files\n(median)", justify="right")
    table.add_column("LOC", justify="right")
    table.add_column("Adj. LOC", justify="right")

    for ind in sorted(metrics.individual, key=lambda x: x.author):
        table.add_row(
            ind.author,
            str(ind.merge_request_count),
            _color_lower_better(ind.cycle_time_days, "cycle_time_days"),
            _color_lower_better(ind.lead_time_days, "lead_time_days"),
            _color_deploy_freq(ind.deployment_frequency),
            _color_lower_better(ind.pr_size_median_lines, "pr_lines"),
            _color_lower_better(ind.pr_size_median_files, "pr_files"),
            str(ind.lines_of_code),
            str(ind.adjusted_lines_of_code),
        )

    console.print(table)

    # Team-level metrics
    console.print(f"\n[bold]Team-Level[/bold]")
    rt = metrics.review_turnaround_days
    console.print(f"  Review turnaround: {_color_lower_better(rt, 'review_turnaround_days')} days (target: ≤1)")

    # Incidents
    if metrics.incidents:
        console.print(f"\n[bold]Incidents (this period)[/bold]")
        for sev in ["A", "B", "C", "D"]:
            count = metrics.incidents.get(sev, 0)
            target = INCIDENT_TARGETS.get(sev, 0)
            color = "green" if count <= target else "red"
            console.print(f"  {sev}: [{color}]{count}[/{color}] (target: ≤{target}/year)")
    else:
        console.print("  No incidents recorded for this period.")

    console.print()
