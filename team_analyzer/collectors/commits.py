"""Fetch first commit per MR to compute cycle time."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed

from team_analyzer.config import GITLAB_CONCURRENCY
from team_analyzer.gitlab_client import GitLabClient
from team_analyzer.models import MergeRequestData


def _fetch_first_commit(client: GitLabClient, mr: MergeRequestData) -> str | None:
    try:
        commits = client.project_get_all(
            mr.project_id,
            f"merge_requests/{mr.iid}/commits",
            per_page=100,
        )
        if commits:
            return commits[-1].get("created_at")
    except Exception:
        pass
    return None


def enrich_first_commit(
    client: GitLabClient,
    merge_requests: list[MergeRequestData],
    verbose: bool = False,
) -> None:
    """Mutate each MR to set first_commit_at from the commits API."""
    if verbose:
        print(f"  Fetching commits for {len(merge_requests)} MRs ({GITLAB_CONCURRENCY} parallel)...")

    done = 0
    with ThreadPoolExecutor(max_workers=GITLAB_CONCURRENCY) as pool:
        futures = {pool.submit(_fetch_first_commit, client, mr): mr for mr in merge_requests}
        for future in as_completed(futures):
            mr = futures[future]
            result = future.result()
            if result:
                mr.first_commit_at = result
            done += 1
            if verbose:
                print(f"  commits [{done}/{len(merge_requests)}] project={mr.project_id} !{mr.iid}")
