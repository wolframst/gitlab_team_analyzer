"""Fetch first commit per MR to compute cycle time."""

from __future__ import annotations

from team_analyzer.gitlab_client import GitLabClient
from team_analyzer.models import MergeRequestData


def enrich_first_commit(
    client: GitLabClient,
    merge_requests: list[MergeRequestData],
    verbose: bool = False,
) -> None:
    """Mutate each MR to set first_commit_at from the commits API."""
    for i, mr in enumerate(merge_requests):
        if verbose:
            print(f"  commits [{i+1}/{len(merge_requests)}] project={mr.project_id} !{mr.iid}")
        try:
            commits = client.project_get_all(
                mr.project_id,
                f"merge_requests/{mr.iid}/commits",
                per_page=100,
            )
            if commits:
                oldest = commits[-1]
                mr.first_commit_at = oldest.get("created_at")
        except Exception:
            pass
