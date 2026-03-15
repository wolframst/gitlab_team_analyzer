"""Fetch last approval timestamp per MR from notes API."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed

from team_analyzer.config import GITLAB_CONCURRENCY
from team_analyzer.gitlab_client import GitLabClient
from team_analyzer.models import MergeRequestData


def _fetch_approval(client: GitLabClient, mr: MergeRequestData) -> str | None:
    try:
        notes = client.project_get_all(
            mr.project_id,
            f"merge_requests/{mr.iid}/notes",
            params={"sort": "asc"},
            per_page=100,
        )
        for note in reversed(notes):
            if note.get("system") and "approved this merge request" in note.get("body", ""):
                return note["created_at"]
    except Exception:
        pass
    return None


def enrich_approvals(
    client: GitLabClient,
    merge_requests: list[MergeRequestData],
    verbose: bool = False,
) -> None:
    """Mutate each MR to set approved_at from the notes API."""
    if verbose:
        print(f"  Fetching approvals for {len(merge_requests)} MRs ({GITLAB_CONCURRENCY} parallel)...")

    done = 0
    with ThreadPoolExecutor(max_workers=GITLAB_CONCURRENCY) as pool:
        futures = {pool.submit(_fetch_approval, client, mr): mr for mr in merge_requests}
        for future in as_completed(futures):
            mr = futures[future]
            result = future.result()
            if result:
                mr.approved_at = result
            done += 1
            if verbose:
                print(f"  approvals [{done}/{len(merge_requests)}] project={mr.project_id} !{mr.iid}")
