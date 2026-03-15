"""HTML dashboard report using Jinja2 + Chart.js."""

from __future__ import annotations

from calendar import monthrange
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import median

from jinja2 import Environment, FileSystemLoader

from team_analyzer.config import INCIDENT_TARGETS
from team_analyzer.models import TeamMetrics, MergeRequestData
from team_analyzer.metrics import delivery, sustainability
from team_analyzer import store


def _compute_monthly_metrics(by_month: dict[str, list[MergeRequestData]]) -> dict:
    """Compute metrics for a set of MRs grouped by month."""
    labels = []
    cycle_time = []
    lead_time = []
    deploy_freq = []
    pr_size = []
    review_turnaround = []
    loc = []
    adj_loc = []
    mr_count = []
    mrs_per_day = []

    for month in sorted(by_month.keys()):
        mrs = by_month[month]
        labels.append(month)
        mr_count.append(len(mrs))

        # MRs per working day (excluding weekends)
        year, mon = int(month[:4]), int(month[5:7])
        days_in_month = monthrange(year, mon)[1]
        workdays = sum(1 for d in range(1, days_in_month + 1)
                       if date(year, mon, d).weekday() < 5)
        mrs_per_day.append(round(len(mrs) / workdays, 2))

        ct_vals = [ct for mr in mrs if (ct := delivery.cycle_time(mr)) is not None]
        cycle_time.append(round(median(ct_vals), 2) if ct_vals else None)

        lt_vals = [lt for mr in mrs if (lt := delivery.lead_time(mr)) is not None]
        lead_time.append(round(median(lt_vals), 2) if lt_vals else None)

        deploy_freq.append(round(len(mrs) / 4.33, 1))

        filtered_mrs = sustainability.filter_outliers(mrs)
        ps_vals = [sustainability.pr_size(mr) for mr in filtered_mrs]
        pr_size.append(round(median(ps_vals), 0) if ps_vals else None)

        rt_vals = [rt for mr in mrs if (rt := sustainability.review_turnaround(mr)) is not None]
        review_turnaround.append(round(median(rt_vals), 2) if rt_vals else None)

        loc.append(sustainability.lines_of_code(mrs))
        adj_loc.append(sustainability.adjusted_lines_of_code(mrs))

    return {
        "labels": labels,
        "cycle_time": cycle_time,
        "lead_time": lead_time,
        "deploy_freq": deploy_freq,
        "pr_size": pr_size,
        "review_turnaround": review_turnaround,
        "loc": loc,
        "adj_loc": adj_loc,
        "mr_count": mr_count,
        "mrs_per_day": mrs_per_day,
    }


def _build_trend_data() -> tuple[dict, dict[str, dict]]:
    """Build team-level and per-developer monthly trend data.

    Returns (team_trend, dev_trends) where dev_trends maps author -> trend dict.
    """
    empty = {"labels": [], "cycle_time": [], "lead_time": [],
             "deploy_freq": [], "pr_size": [], "review_turnaround": [],
             "loc": [], "adj_loc": [], "mr_count": []}

    try:
        _, _, all_mrs = store.load_raw()
    except FileNotFoundError:
        return empty, {}

    if not all_mrs:
        return empty, {}

    # Group by month (team level)
    team_by_month: dict[str, list[MergeRequestData]] = defaultdict(list)
    # Group by author then month (individual level)
    dev_by_author_month: dict[str, dict[str, list[MergeRequestData]]] = defaultdict(lambda: defaultdict(list))

    for mr in all_mrs:
        if mr.merged_at:
            month_key = mr.merged_at[:7]
            team_by_month[month_key].append(mr)
            dev_by_author_month[mr.author][month_key].append(mr)

    if not team_by_month:
        return empty, {}

    team_trend = _compute_monthly_metrics(team_by_month)

    dev_trends = {}
    for author in sorted(dev_by_author_month.keys()):
        dev_trends[author] = _compute_monthly_metrics(dev_by_author_month[author])

    return team_trend, dev_trends


def generate_html(metrics: TeamMetrics, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    template_dir = Path(__file__).parent.parent / "templates"
    env = Environment(loader=FileSystemLoader(str(template_dir)), autoescape=True)
    template = env.get_template("dashboard.html")

    individuals = sorted(metrics.individual, key=lambda x: x.author)
    authors = [i.author for i in individuals]

    trend, dev_trends = _build_trend_data()

    html = template.render(
        period_start=metrics.period_start,
        period_end=metrics.period_end,
        weeks=metrics.weeks,
        review_turnaround=metrics.review_turnaround_days,
        incidents=metrics.incidents,
        targets=INCIDENT_TARGETS,
        individuals=individuals,
        authors=authors,
        cycle_times=[i.cycle_time_days for i in individuals],
        lead_times=[i.lead_time_days for i in individuals],
        deploy_freqs=[i.deployment_frequency for i in individuals],
        pr_sizes=[i.pr_size_median_lines for i in individuals],
        locs=[i.lines_of_code for i in individuals],
        adj_locs=[i.adjusted_lines_of_code for i in individuals],
        trend=trend,
        dev_trends=dev_trends,
    )

    path = output_dir / "dashboard.html"
    path.write_text(html)
    return path
