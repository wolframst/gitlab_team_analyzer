"""Fetch last approval timestamp per MR from notes API."""

from __future__ import annotations

from team_analyzer.gitlab_client import GitLabClient
from team_analyzer.models import MergeRequestData


def enrich_approvals(
    client: GitLabClient,
    merge_requests: list[MergeRequestData],
    verbose: bool = False,
) -> None:
    """Mutate each MR to set approved_at from the notes API.

    System notes with body "approved this merge request" contain the
    approval timestamp. We take the latest one as "ready to merge".
    """
    for i, mr in enumerate(merge_requests):
        if verbose:
            print(f"  approvals [{i+1}/{len(merge_requests)}] project={mr.project_id} !{mr.iid}")
        try:
            notes = client.project_get_all(
                mr.project_id,
                f"merge_requests/{mr.iid}/notes",
                params={"sort": "asc"},
                per_page=100,
            )
            # Find the last approval note
            for note in reversed(notes):
                if note.get("system") and "approved this merge request" in note.get("body", ""):
                    mr.approved_at = note["created_at"]
                    break
        except Exception:
            pass
