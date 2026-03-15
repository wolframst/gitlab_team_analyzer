"""Fetch merge requests with diff stats from GitLab (group-wide)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from fnmatch import fnmatch

from team_analyzer.config import FIXTURE_PATTERNS, GITLAB_CONCURRENCY
from team_analyzer.gitlab_client import GitLabClient
from team_analyzer.models import MergeRequestData


def _is_fixture(filepath: str) -> bool:
    return any(fnmatch(filepath, pat) for pat in FIXTURE_PATTERNS)


def _fetch_changes(client: GitLabClient, project_id: int, iid: int) -> tuple[int, int, int, list]:
    """Fetch per-file changes for a single MR. Returns (additions, deletions, files, file_stats)."""
    try:
        changes = client.project_get(project_id, f"merge_requests/{iid}/changes")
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
        return total_add, total_del, files_counted, file_stats
    except Exception:
        return 0, 0, 0, []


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

    # Filter to MRs actually merged in the window
    filtered = []
    for mr in mrs_raw:
        merged_at = mr.get("merged_at")
        if merged_at and f"{start}T00:00:00" <= merged_at <= f"{end}T23:59:59":
            filtered.append(mr)

    if verbose:
        print(f"  Fetching diff stats for {len(filtered)} MRs ({GITLAB_CONCURRENCY} parallel)...")

    # Fetch changes in parallel
    results: list[MergeRequestData] = [None] * len(filtered)  # type: ignore

    def _process(idx: int, mr: dict) -> tuple[int, MergeRequestData]:
        project_id = mr["project_id"]
        total_add, total_del, files_counted, file_stats = _fetch_changes(client, project_id, mr["iid"])
        return idx, MergeRequestData(
            iid=mr["iid"],
            project_id=project_id,
            title=mr["title"],
            author=mr.get("author", {}).get("username", "unknown"),
            state=mr["state"],
            created_at=mr["created_at"],
            merged_at=mr["merged_at"],
            additions=total_add,
            deletions=total_del,
            changed_files=files_counted,
            file_stats=file_stats,
        )

    done = 0
    with ThreadPoolExecutor(max_workers=GITLAB_CONCURRENCY) as pool:
        futures = {pool.submit(_process, i, mr): i for i, mr in enumerate(filtered)}
        for future in as_completed(futures):
            idx, mr_data = future.result()
            results[idx] = mr_data
            done += 1
            if verbose:
                print(f"  [{done}/{len(filtered)}] project={mr_data.project_id} !{mr_data.iid} {mr_data.title[:60]}")

    return results
