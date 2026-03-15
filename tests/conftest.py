"""Shared fixtures for tests."""

import pytest

from team_analyzer.models import MergeRequestData


@pytest.fixture
def sample_mrs() -> list[MergeRequestData]:
    """A set of sample merge requests for testing."""
    return [
        MergeRequestData(
            iid=1, project_id=100,
            title="Add user login",
            author="alice",
            state="merged",
            created_at="2026-03-01T10:00:00+00:00",
            merged_at="2026-03-02T14:00:00+00:00",
            additions=80,
            deletions=20,
            changed_files=5,
            first_commit_at="2026-03-01T08:00:00+00:00",
            approved_at="2026-03-02T12:00:00+00:00",
        ),
        MergeRequestData(
            iid=2, project_id=100,
            title="Fix billing bug",
            author="alice",
            state="merged",
            created_at="2026-03-03T09:00:00+00:00",
            merged_at="2026-03-04T11:00:00+00:00",
            additions=30,
            deletions=10,
            changed_files=3,
            first_commit_at="2026-03-03T07:00:00+00:00",
            approved_at="2026-03-04T09:00:00+00:00",
        ),
        MergeRequestData(
            iid=3, project_id=200,
            title="Refactor API client",
            author="bob",
            state="merged",
            created_at="2026-03-01T12:00:00+00:00",
            merged_at="2026-03-05T10:00:00+00:00",
            additions=200,
            deletions=150,
            changed_files=12,
            first_commit_at="2026-03-01T09:00:00+00:00",
            approved_at="2026-03-04T16:00:00+00:00",
        ),
        MergeRequestData(
            iid=4, project_id=200,
            title="Auto-generated schema update",
            author="bob",
            state="merged",
            created_at="2026-03-02T08:00:00+00:00",
            merged_at="2026-03-02T09:00:00+00:00",
            additions=2000,
            deletions=1500,
            changed_files=2,
            first_commit_at="2026-03-02T07:00:00+00:00",
            approved_at=None,
        ),
        MergeRequestData(
            iid=5, project_id=100,
            title="Update docs",
            author="charlie",
            state="merged",
            created_at="2026-03-04T10:00:00+00:00",
            merged_at="2026-03-04T12:00:00+00:00",
            additions=15,
            deletions=5,
            changed_files=1,
            first_commit_at="2026-03-04T09:30:00+00:00",
            approved_at="2026-03-04T11:00:00+00:00",
        ),
    ]
