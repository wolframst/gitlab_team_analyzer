"""Thin HTTP wrapper around the GitLab API with pagination support."""

from __future__ import annotations

from typing import Any
import requests

from team_analyzer.config import GITLAB_API_BASE, get_gitlab_token, get_gitlab_group


class GitLabClient:
    """Low-level GitLab REST API client with automatic pagination.

    Supports both group-level and project-level endpoints.
    Group-level endpoints are used to list MRs across all projects.
    Project-level endpoints are used for per-MR details (changes, commits, deployments).
    """

    def __init__(self, token: str | None = None, group: str | None = None, base_url: str = GITLAB_API_BASE):
        self.base_url = base_url
        self.group_path = group or get_gitlab_group()
        self.session = requests.Session()
        self.session.headers["PRIVATE-TOKEN"] = token or get_gitlab_token()

    def _group_url(self, path: str) -> str:
        return f"{self.base_url}/groups/{self.group_path}/{path}"

    def _project_url(self, project_id: int, path: str) -> str:
        return f"{self.base_url}/projects/{project_id}/{path}"

    def _paginate(
        self,
        url: str,
        params: dict | None = None,
        per_page: int = 100,
        max_pages: int = 50,
    ) -> list[dict]:
        """GET with automatic page pagination. Returns all items."""
        params = dict(params or {})
        params["per_page"] = per_page

        results: list[dict] = []
        page = 1
        while page <= max_pages:
            params["page"] = page
            resp = self.session.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            if not data:
                break
            results.extend(data)
            next_page = resp.headers.get("x-next-page", "")
            if not next_page:
                break
            page = int(next_page)

        return results

    # --- Group-level methods ---

    def group_get_all(
        self,
        path: str,
        params: dict | None = None,
        per_page: int = 100,
        max_pages: int = 50,
    ) -> list[dict]:
        """GET all items from a group-level endpoint with pagination."""
        url = self._group_url(path)
        return self._paginate(url, params, per_page, max_pages)

    # --- Project-level methods ---

    def project_get(self, project_id: int, path: str, params: dict | None = None) -> Any:
        """GET a single resource from a project-level endpoint."""
        url = self._project_url(project_id, path)
        resp = self.session.get(url, params=params or {})
        resp.raise_for_status()
        return resp.json()

    def project_get_all(
        self,
        project_id: int,
        path: str,
        params: dict | None = None,
        per_page: int = 100,
        max_pages: int = 50,
    ) -> list[dict]:
        """GET all items from a project-level endpoint with pagination."""
        url = self._project_url(project_id, path)
        return self._paginate(url, params, per_page, max_pages)
