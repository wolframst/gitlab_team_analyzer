"""Configuration: API settings, metric thresholds, exclusion patterns."""

import os

from dotenv import load_dotenv

load_dotenv()

# GitLab API
GITLAB_API_BASE = "https://gitlab.com/api/v4"
GITLAB_TOKEN_ENV = "GITLAB_TOKEN_CLAUDE"
GITLAB_GROUP_ENV = "GITLAB_GROUP"
GITLAB_CONCURRENCY = int(os.environ.get("GITLAB_CONCURRENCY", "10"))

# Default environment for deployments
DEFAULT_ENVIRONMENT = "production"

# Metric thresholds: (green_max, yellow_max) — above yellow_max is red
# For "lower is better" metrics (days)
THRESHOLDS = {
    "cycle_time_days": (2.0, 4.0),
    "lead_time_days": (3.0, 5.0),
    "review_turnaround_days": (1.0, 2.0),
    "pr_lines": (200, 400),       # upper bound
    "pr_files": (15, 25),         # upper bound
}

# Deployment frequency: "higher is better" — (green_min, yellow_min)
DEPLOY_FREQ_THRESHOLDS = (5, 3)  # >=5 green, >=3 yellow, <3 red

# Incident targets per year
INCIDENT_TARGETS = {"A": 0, "B": 0, "C": 4, "D": 6}

# File patterns excluded from PR size calculation
FIXTURE_PATTERNS = [
    "*/fixtures/*",
    "*/test_data/*",
    "*/__snapshots__/*",
    "*.lock",
    "*.generated.*",
]

# PR size ideal range
PR_SIZE_IDEAL = (50, 200)  # lines
PR_FILES_MAX = 15


def get_gitlab_token() -> str:
    token = os.environ.get(GITLAB_TOKEN_ENV)
    if not token:
        raise RuntimeError(
            f"Environment variable {GITLAB_TOKEN_ENV} is not set. "
            f"Export it or add it to a .env file."
        )
    return token


def get_gitlab_group() -> str:
    group = os.environ.get(GITLAB_GROUP_ENV)
    if not group:
        raise RuntimeError(
            f"Environment variable {GITLAB_GROUP_ENV} is not set. "
            f"Export it or add it to a .env file."
        )
    return group
