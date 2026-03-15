"""Tests for GitLab client with mocked HTTP."""

import responses

from team_analyzer.gitlab_client import GitLabClient


@responses.activate
def test_project_get_single_resource():
    responses.add(
        responses.GET,
        "https://gitlab.com/api/v4/projects/42/merge_requests/1",
        json={"iid": 1, "title": "Test MR"},
        status=200,
    )
    client = GitLabClient(token="test-token", group="test-group")
    result = client.project_get(42, "merge_requests/1")
    assert result["iid"] == 1


@responses.activate
def test_group_get_all_paginates():
    # Page 1
    responses.add(
        responses.GET,
        "https://gitlab.com/api/v4/groups/test-group/merge_requests",
        json=[{"iid": 1}, {"iid": 2}],
        status=200,
        headers={"x-next-page": "2"},
    )
    # Page 2
    responses.add(
        responses.GET,
        "https://gitlab.com/api/v4/groups/test-group/merge_requests",
        json=[{"iid": 3}],
        status=200,
        headers={},
    )
    client = GitLabClient(token="test-token", group="test-group")
    result = client.group_get_all("merge_requests")
    assert len(result) == 3
    assert [r["iid"] for r in result] == [1, 2, 3]


@responses.activate
def test_group_get_all_empty():
    responses.add(
        responses.GET,
        "https://gitlab.com/api/v4/groups/test-group/merge_requests",
        json=[],
        status=200,
    )
    client = GitLabClient(token="test-token", group="test-group")
    result = client.group_get_all("merge_requests")
    assert result == []


@responses.activate
def test_project_get_all_paginates():
    responses.add(
        responses.GET,
        "https://gitlab.com/api/v4/projects/42/merge_requests/1/commits",
        json=[{"id": "abc"}, {"id": "def"}],
        status=200,
        headers={},
    )
    client = GitLabClient(token="test-token", group="test-group")
    result = client.project_get_all(42, "merge_requests/1/commits")
    assert len(result) == 2
