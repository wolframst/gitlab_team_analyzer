# Team Analyzer

A CLI tool that pulls delivery, quality, and sustainability metrics from the GitLab API and produces color-coded terminal reports, interactive HTML dashboards, and CSV/JSON exports. Metrics are tracked per individual developer and at team level, with monthly trend charts.

## What It Measures

| Category | Metric | Scope | Description |
|---|---|---|---|
| Delivery | Cycle time | Individual | First commit &rarr; last approval (days) |
| Delivery | Lead time | Individual | First commit &rarr; merge (days) |
| Delivery | Deployment frequency | Individual | Merged MRs per week |
| Quality | Production incidents | Team | Count by severity (A/B/C/D) from `incidents.yaml` |
| Sustainability | PR size | Individual | Median lines changed (excl. fixtures), median files |
| Sustainability | Lines of code | Individual | Total additions + deletions |
| Sustainability | Adjusted lines of code | Individual | Same as above, but with IQR outlier filter applied |
| Sustainability | Review turnaround | Team | Median time from MR creation to merge (days) |

## How It Works

Two-step workflow:

1. **`team-analyzer update`** &mdash; Fetches data from the GitLab API (all projects in the configured group), computes metrics, and persists results to local JSON files. Run this periodically.
2. **`team-analyzer report`** &mdash; Reads persisted data and generates reports. No API calls needed &mdash; works fully offline.

Data is stored locally in `data/` (gitignored, overwritten on each update):
- `data/raw.json` &mdash; Raw MR data with commit and approval timestamps
- `data/metrics.json` &mdash; Computed metrics

## Setup

### Requirements

- Python 3.11+
- A GitLab personal access token with `read_api` scope

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd team-analyzer

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install
pip install -e ".[dev]"
```

### Configuration

Create a `.env` file in the project root:

```
GITLAB_TOKEN_CLAUDE=glpat-xxxxxxxxxxxxxxxxxxxx
GITLAB_GROUP=your-gitlab-group
```

| Variable | Description |
|---|---|
| `GITLAB_TOKEN_CLAUDE` | GitLab personal access token with `read_api` scope |
| `GITLAB_GROUP` | GitLab group path (e.g. `my-org` for `gitlab.com/my-org`) |

Alternatively, export these as environment variables in your shell.

## Usage

### Fetch Data

```bash
# Fetch last month (default)
team-analyzer update

# Fetch current month so far
team-analyzer update --period this-month

# Fetch last 6 months including current month
team-analyzer update --period last-6-months

# Fetch a custom date range
team-analyzer update --period 2025-01-01:2025-06-30

# Show per-MR progress
team-analyzer update --period last-6-months --verbose
```

#### Available Periods

| Period | Description |
|---|---|
| `this-month` | 1st of current month through today |
| `last-month` | Previous full calendar month (default) |
| `last-week` | Previous Monday through Sunday |
| `last-quarter` | Previous full calendar quarter |
| `last-6-months` | 6 months back through today |
| `last-12-months` | 12 months back through today |
| `YYYY-MM-DD:YYYY-MM-DD` | Custom date range |

### Generate Reports

```bash
# Color-coded terminal table (default)
team-analyzer report

# Interactive HTML dashboard
team-analyzer report --format html
open output/dashboard.html

# All formats at once
team-analyzer report --format cli,html,csv,json

# Custom output directory
team-analyzer report --format html --output-dir ./reports
```

#### Output Formats

| Format | Output | Description |
|---|---|---|
| `cli` | Terminal | Color-coded Rich table with green/yellow/red thresholds |
| `html` | `output/dashboard.html` | Interactive Chart.js dashboard with team/developer view selector |
| `csv` | `output/report.csv` | Individual metrics per row |
| `json` | `output/report.json` | Full metrics structure |

### HTML Dashboard

The HTML dashboard includes:

- **View selector** &mdash; Switch between Team Overview and individual developer views
- **Team trend charts** (monthly bars) &mdash; Cycle time, lead time, review turnaround, MRs/month, MRs/day (working days), PR size, lines of code
- **Individual comparison charts** &mdash; Side-by-side bars per developer for the selected period
- **Developer trend charts** &mdash; Per-developer monthly breakdown when selecting an individual

### Incident Tracking

Incidents are stored in `incidents.yaml` (committed to the repo).

```bash
# Add an incident
team-analyzer incident add \
  --date 2025-03-10 \
  --severity C \
  --description "Login timeout under load"

# Add an incident caused by our team
team-analyzer incident add \
  --date 2025-03-12 \
  --severity B \
  --description "Payment processing failure" \
  --caused-by-us

# List all incidents
team-analyzer incident list

# List incidents for a specific year
team-analyzer incident list --year 2025
```

Severity levels: **A** (critical), **B** (major), **C** (minor), **D** (cosmetic).

## Metric Details

### Cycle Time

Time from the first commit on a branch to the last approval on the merge request. Measures how long code takes to become "ready to merge". Computed from the MR commits API and MR notes API (approval events).

### Lead Time

Time from the first commit to the actual merge. Measures the full delivery pipeline from code to main branch.

### Deployment Frequency

Number of merged MRs per author per week in the period.

### PR Size

Median lines changed (additions + deletions) per merge request, **excluding fixture files**. Files matching these patterns are excluded:
- `*/fixtures/*`, `*/test_data/*`, `*/__snapshots__/*`
- `*.lock`, `*.generated.*`

### Adjusted Lines of Code

Total lines of code with outlier MRs removed using the IQR method (Tukey fence: Q3 + 1.5 &times; IQR). This filters out auto-generated code like schema updates or lock file changes, giving a more meaningful measure of actual coding output.

### Review Turnaround

Median time from MR creation to merge across the entire team.

### MRs/Day

MR count per month divided by working days (Monday&ndash;Friday) in that month. Gives a normalized throughput metric that's comparable across months of different lengths and holiday periods.

## Project Structure

```
team-analyzer/
├── .env                        # GitLab token and group (gitignored)
├── .env.example                # Template for .env
├── pyproject.toml              # Package config and dependencies
├── incidents.yaml              # Manual incident log
├── data/                       # Persisted data (gitignored)
│   ├── raw.json                # Raw MR data from GitLab
│   └── metrics.json            # Computed metrics
├── output/                     # Generated reports (gitignored)
│   ├── dashboard.html
│   ├── report.csv
│   └── report.json
├── team_analyzer/
│   ├── cli.py                  # Click CLI: update, report, incident
│   ├── config.py               # Thresholds, patterns, env var loading
│   ├── gitlab_client.py        # HTTP client with pagination
│   ├── models.py               # Dataclasses (MergeRequestData, metrics)
│   ├── store.py                # JSON persistence
│   ├── collectors/
│   │   ├── merge_requests.py   # Fetch MRs + diff stats (group-wide)
│   │   ├── commits.py          # First commit per MR
│   │   └── approvals.py        # Last approval timestamp from MR notes
│   ├── metrics/
│   │   ├── delivery.py         # Cycle time, lead time, deploy frequency
│   │   ├── quality.py          # Incident tracking from YAML
│   │   └── sustainability.py   # PR size, LOC, adjusted LOC, review turnaround
│   ├── reports/
│   │   ├── cli_report.py       # Rich terminal tables
│   │   ├── html_report.py      # Jinja2 + Chart.js dashboard
│   │   └── export.py           # CSV and JSON export
│   └── templates/
│       └── dashboard.html      # Jinja2 template
└── tests/
    ├── conftest.py             # Shared test fixtures
    ├── test_delivery.py
    ├── test_sustainability.py
    ├── test_gitlab_client.py   # Mocked HTTP tests
    └── test_reports.py
```

## Running Tests

```bash
source .venv/bin/activate
pytest -v
```

Tests use mocked HTTP responses (via the `responses` library) and synthetic data &mdash; no GitLab access needed.

## Dependencies

| Package | Purpose |
|---|---|
| click | CLI framework |
| requests | HTTP client for GitLab API |
| rich | Color-coded terminal tables |
| jinja2 | HTML dashboard templating |
| pyyaml | Incident YAML parsing |
| python-dotenv | Load `.env` configuration |
| pytest | Testing (dev) |
| responses | HTTP mocking for tests (dev) |

## License

MIT
