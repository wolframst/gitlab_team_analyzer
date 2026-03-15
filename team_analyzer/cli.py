"""CLI entry point: update, report, incident subcommands."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import click

from team_analyzer.models import IndividualMetrics, TeamMetrics


def _months_ago(today: date, n: int) -> date:
    """Return the first day of the month that is n months before today."""
    month = today.month - n
    year = today.year
    while month <= 0:
        month += 12
        year -= 1
    return date(year, month, 1)


def _parse_period(period: str) -> tuple[str, str]:
    """Parse period string into (start_date, end_date) as YYYY-MM-DD."""
    today = date.today()
    if period == "this-month":
        start = today.replace(day=1)
        return str(start), str(today)
    elif period == "last-week":
        last_monday = today - timedelta(days=today.weekday() + 7)
        last_sunday = last_monday + timedelta(days=6)
        return str(last_monday), str(last_sunday)
    elif period == "last-month":
        first_of_this_month = today.replace(day=1)
        last_day_prev = first_of_this_month - timedelta(days=1)
        first_of_prev = last_day_prev.replace(day=1)
        return str(first_of_prev), str(last_day_prev)
    elif period == "last-quarter":
        quarter = (today.month - 1) // 3
        if quarter == 0:
            start = date(today.year - 1, 10, 1)
            end = date(today.year - 1, 12, 31)
        else:
            start_month = (quarter - 1) * 3 + 1
            end_month = start_month + 2
            start = date(today.year, start_month, 1)
            if end_month == 12:
                end = date(today.year, 12, 31)
            else:
                end = date(today.year, end_month + 1, 1) - timedelta(days=1)
        return str(start), str(end)
    elif period == "last-6-months":
        start = _months_ago(today, 6)
        return str(start), str(today)
    elif period == "last-12-months":
        start = _months_ago(today, 12)
        return str(start), str(today)
    elif ":" in period:
        parts = period.split(":", 1)
        return parts[0].strip(), parts[1].strip()
    else:
        raise click.BadParameter(
            f"Invalid period: {period}. Use: this-month, last-month, last-week, "
            "last-quarter, last-6-months, last-12-months, or YYYY-MM-DD:YYYY-MM-DD."
        )


PERIOD_HELP = """\b
Period presets:
  this-month       1st of current month through today
  last-month       previous full calendar month (default for update)
  last-week        previous Monday through Sunday
  last-quarter     previous full calendar quarter (Q1/Q2/Q3/Q4)
  last-6-months    6 months back through today
  last-12-months   12 months back through today
  YYYY-MM-DD:YYYY-MM-DD   custom date range"""


@click.group()
def cli():
    """Team delivery, quality, and sustainability metrics from GitLab.

    \b
    Two-step workflow:
      1. team-analyzer update   Fetch data from GitLab API, compute metrics,
                                and persist results to data/ directory.
      2. team-analyzer report   Generate reports from persisted data (offline,
                                no API calls). Outputs CLI tables, HTML
                                dashboard, or CSV/JSON exports.

    \b
    Data is stored locally (overwritten on each update):
      data/raw.json       Raw MR data
      data/metrics.json   Computed metrics

    \b
    Incident tracking:
      team-analyzer incident add    Add a production incident to incidents.yaml
      team-analyzer incident list   List recorded incidents
    """
    pass


@cli.command()
@click.option("--period", default="last-month", help=PERIOD_HELP)
@click.option("--verbose", is_flag=True, help="Show detailed API fetch progress per MR.")
def update(period: str, verbose: bool):
    """Fetch data from GitLab and compute metrics.

    \b
    Connects to the GitLab API (group from GITLAB_GROUP env var), fetches all merged MRs
    in the given period, enriches them with commit and approval data,
    computes delivery/quality/sustainability metrics, and persists
    everything to data/raw/ and data/metrics/.

    \b
    Requires GITLAB_TOKEN_CLAUDE environment variable to be set.

    \b
    Examples:
      team-analyzer update                              # last month (default)
      team-analyzer update --period this-month          # current month so far
      team-analyzer update --period last-quarter        # previous full quarter
      team-analyzer update --period 2026-01-01:2026-03-31
    """
    from team_analyzer.gitlab_client import GitLabClient
    from team_analyzer.collectors.merge_requests import fetch_merge_requests
    from team_analyzer.collectors.commits import enrich_first_commit
    from team_analyzer.collectors.approvals import enrich_approvals
    from team_analyzer.metrics import delivery, sustainability, quality
    from team_analyzer import store

    start, end = _parse_period(period)
    click.echo(f"Updating metrics for {start} → {end}")

    client = GitLabClient()

    # Step 1: Fetch MRs
    click.echo("Fetching merge requests...")
    mrs = fetch_merge_requests(client, start, end, verbose=verbose)
    click.echo(f"  Found {len(mrs)} merged MRs")

    if not mrs:
        click.echo("No merge requests found for this period.")
        return

    # Step 2: Enrich with first commit dates
    click.echo("Fetching first commits...")
    enrich_first_commit(client, mrs, verbose=verbose)

    # Step 3: Enrich with approval dates
    click.echo("Fetching approvals...")
    enrich_approvals(client, mrs, verbose=verbose)

    # Save raw data
    raw_path = store.save_raw(start, end, mrs)
    click.echo(f"Raw data saved to {raw_path}")

    # Step 4: Compute metrics
    click.echo("Computing metrics...")
    start_dt = datetime.fromisoformat(start)
    end_dt = datetime.fromisoformat(end)
    weeks = max((end_dt - start_dt).days / 7, 0.001)

    # Group MRs by author
    by_author: dict[str, list] = defaultdict(list)
    for mr in mrs:
        by_author[mr.author].append(mr)

    individuals = []
    for author, author_mrs in by_author.items():
        individuals.append(IndividualMetrics(
            author=author,
            cycle_time_days=delivery.median_cycle_time(author_mrs),
            lead_time_days=delivery.median_lead_time(author_mrs),
            deployment_frequency=delivery.deployment_frequency(author_mrs, weeks),
            pr_size_median_lines=sustainability.median_pr_size(author_mrs),
            pr_size_median_files=sustainability.median_pr_files(author_mrs),
            lines_of_code=sustainability.lines_of_code(author_mrs),
            adjusted_lines_of_code=sustainability.adjusted_lines_of_code(author_mrs),
            merge_request_count=len(author_mrs),
        ))

    # Team-level
    incidents = quality.load_incidents()
    period_incidents = quality.filter_incidents(incidents, start, end)

    team = TeamMetrics(
        period_start=start,
        period_end=end,
        weeks=round(weeks, 1),
        review_turnaround_days=sustainability.median_review_turnaround(mrs),
        incidents=quality.count_by_severity(period_incidents),
        individual=individuals,
    )

    metrics_path = store.save_metrics(start, end, team)
    click.echo(f"Metrics saved to {metrics_path}")
    click.echo("Done!")


@cli.command()
@click.option("--format", "formats", default="cli", help="""\b
Output format(s), comma-separated:
  cli    Color-coded terminal table (default)
  html   Interactive Chart.js dashboard (dashboard.html)
  json   Full metrics as JSON (report.json)
  csv    Individual metrics as CSV (report.csv)
Example: --format cli,html,csv""")
@click.option("--output-dir", default="./output", type=click.Path(), help="Output directory for html/csv/json files.")
def report(formats: str, output_dir: str):
    """Generate reports from persisted data (no API calls).

    \b
    Reads previously fetched metrics from data/metrics.json and renders
    them in the requested format(s). Run 'team-analyzer update' first
    to populate the data.

    \b
    Examples:
      team-analyzer report                              # CLI table
      team-analyzer report --format html                # HTML dashboard
      team-analyzer report --format cli,html,csv,json   # all formats
      team-analyzer report --format html --output-dir ./reports
    """
    from team_analyzer import store

    if not store.has_data():
        click.echo("No data found. Run 'team-analyzer update' first.")
        return

    metrics = store.load_metrics()
    fmt_list = [f.strip() for f in formats.split(",")]
    out = Path(output_dir)

    for fmt in fmt_list:
        if fmt == "cli":
            from team_analyzer.reports.cli_report import print_report
            print_report(metrics)
        elif fmt == "html":
            from team_analyzer.reports.html_report import generate_html
            path = generate_html(metrics, out)
            click.echo(f"HTML dashboard: {path}")
        elif fmt == "json":
            from team_analyzer.reports.export import export_json
            path = export_json(metrics, out)
            click.echo(f"JSON export: {path}")
        elif fmt == "csv":
            from team_analyzer.reports.export import export_csv
            path = export_csv(metrics, out)
            click.echo(f"CSV export: {path}")
        else:
            click.echo(f"Unknown format: {fmt}")


@cli.group()
def incident():
    """Manage production incidents.

    \b
    Incidents are stored in incidents.yaml in the project root.
    Severity levels: A (critical), B (major), C (minor), D (cosmetic).
    """
    pass


@incident.command("add")
@click.option("--date", required=True, help="Incident date (YYYY-MM-DD).")
@click.option("--severity", required=True, type=click.Choice(["A", "B", "C", "D"]),
              help="A=critical, B=major, C=minor, D=cosmetic.")
@click.option("--description", required=True, help="Short description of the incident.")
@click.option("--caused-by-us", is_flag=True, help="Flag if the incident was caused by our team.")
def incident_add(date: str, severity: str, description: str, caused_by_us: bool):
    """Add a production incident to incidents.yaml.

    \b
    Examples:
      team-analyzer incident add --date 2026-03-10 --severity C --description "Login timeout"
      team-analyzer incident add --date 2026-03-12 --severity B --description "Payment failure" --caused-by-us
    """
    from team_analyzer.metrics.quality import load_incidents, save_incidents
    from team_analyzer.models import Incident

    incidents = load_incidents()
    incidents.append(Incident(
        date=date,
        severity=severity,
        description=description,
        caused_by_us=caused_by_us,
    ))
    save_incidents(incidents)
    click.echo(f"Added {severity}-incident on {date}: {description}")


@incident.command("list")
@click.option("--year", default=None, type=int, help="Filter by year (e.g. 2026). Shows all if omitted.")
def incident_list(year: int | None):
    """List recorded incidents from incidents.yaml."""
    from team_analyzer.metrics.quality import load_incidents

    incidents = load_incidents()
    if year:
        incidents = [i for i in incidents if i.date.startswith(str(year))]

    if not incidents:
        click.echo("No incidents found.")
        return

    for i in sorted(incidents, key=lambda x: x.date):
        flag = " [caused-by-us]" if i.caused_by_us else ""
        click.echo(f"  {i.date}  {i.severity}  {i.description}{flag}")
