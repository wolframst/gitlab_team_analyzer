"""Fetch merge requests with diff stats from GitLab (group-wide)."""

from __future__ import annotations

from fnmatch import fnmatch

from team_analyzer.config import FIXTURE_PATTERNS
from team_analyzer.gitlab_client import GitLabClient
from team_analyzer.models import MergeRequestData


def _is_fixture(filepath: str) -> bool:
    return any(fnmatch(filepath, pat) for pat in FIXTURE_PATTERNS)


def fetch_merge_requests(
    client: GitLabClient,
    start: str,
    end: str,
    verbose: bool = False,
) -> list[MergeRequestData]:
    """Fetch all merged MRs across the group in [start, end] with diff stats."""
    mrs_raw = client.group_get_all(
        "merge_requests",
        params={
            "state": "merged",
            "updated_after": f"{start}T00:00:00Z",
            "updated_before": f"{end}T23:59:59Z",
            "scope": "all",
            "order_by": "updated_at",
            "sort": "asc",
        },
    )

    results: list[MergeRequestData] = []
    for i, mr in enumerate(mrs_raw):
        merged_at = mr.get("merged_at")
        if not merged_at or merged_at < f"{start}T00:00:00" or merged_at > f"{end}T23:59:59":
            continue

        project_id = mr["project_id"]

        if verbose:
            print(f"  [{i+1}/{len(mrs_raw)}] project={project_id} !{mr['iid']} {mr['title'][:60]}")

        # Fetch per-file changes (project-level endpoint)
        try:
            changes = client.project_get(project_id, f"merge_requests/{mr['iid']}/changes")
            file_stats = []
            total_add = 0
            total_del = 0
            files_counted = 0
            for ch in changes.get("changes", []):
                path = ch.get("new_path", ch.get("old_path", ""))
                diff_text = ch.get("diff", "")
                adds = sum(1 for line in diff_text.splitlines() if line.startswith("+") and not line.startswith("+++"))
                dels = sum(1 for line in diff_text.splitlines() if line.startswith("-") and not line.startswith("---"))
                fixture = _is_fixture(path)
                file_stats.append({
                    "path": path,
                    "additions": adds,
                    "deletions": dels,
                    "fixture": fixture,
                })
                if not fixture:
                    total_add += adds
                    total_del += dels
                    files_counted += 1
        except Exception:
            total_add = 0
            total_del = 0
            files_counted = 0
            file_stats = []

        results.append(MergeRequestData(
            iid=mr["iid"],
            project_id=project_id,
            title=mr["title"],
            author=mr.get("author", {}).get("username", "unknown"),
            state=mr["state"],
            created_at=mr["created_at"],
            merged_at=merged_at,
            additions=total_add,
            deletions=total_del,
            changed_files=files_counted,
            file_stats=file_stats,
        ))

    return results
