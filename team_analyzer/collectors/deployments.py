"""Fetch production deployments and link them to MRs."""

from __future__ import annotations

from collections import defaultdict

from team_analyzer.gitlab_client import GitLabClient
from team_analyzer.models import MergeRequestData


def enrich_deployments(
    client: GitLabClient,
    merge_requests: list[MergeRequestData],
    environment: str = "production",
    verbose: bool = False,
) -> None:
    """Mutate each MR to set deployed_at from the deployments API.

    Deployments are project-scoped, so we group MRs by project and
    fetch deployments per project.
    """
    # Group MRs by project
    by_project: dict[int, dict[int, MergeRequestData]] = defaultdict(dict)
    for mr in merge_requests:
        by_project[mr.project_id][mr.iid] = mr

    for project_id, mr_by_iid in by_project.items():
        if verbose:
            print(f"  Fetching deployments for project={project_id} environment={environment}...")

        try:
            deployments = client.project_get_all(
                project_id,
                "deployments",
                params={
                    "environment": environment,
                    "status": "success",
                    "order_by": "finished_at",
                    "sort": "asc",
                },
            )
        except Exception:
            if verbose:
                print(f"    No deployments found for project={project_id}")
            continue

        if verbose:
            print(f"    Found {len(deployments)} deployments")

        for i, dep in enumerate(deployments):
            dep_id = dep["id"]
            finished_at = dep.get("finished_at")
            if not finished_at:
                continue

            try:
                dep_mrs = client.project_get_all(project_id, f"deployments/{dep_id}/merge_requests")
                for dm in dep_mrs:
                    iid = dm.get("iid")
                    if iid in mr_by_iid and mr_by_iid[iid].deployed_at is None:
                        mr_by_iid[iid].deployed_at = finished_at
            except Exception:
                pass
