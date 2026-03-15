"""Tests for delivery metrics."""

from team_analyzer.metrics.delivery import (
    cycle_time,
    lead_time,
    median_cycle_time,
    median_lead_time,
    deployment_frequency,
)
from team_analyzer.models import MergeRequestData


def test_cycle_time(sample_mrs):
    # MR 1: first_commit 08:00, approved 12:00 next day = ~1.17 days
    ct = cycle_time(sample_mrs[0])
    assert ct is not None
    assert 1.1 < ct < 1.2


def test_cycle_time_none_when_no_approval():
    mr = MergeRequestData(
        iid=99, project_id=100, title="x", author="a", state="merged",
        created_at="2026-03-01T10:00:00+00:00",
        merged_at="2026-03-02T10:00:00+00:00",
        first_commit_at="2026-03-01T08:00:00+00:00",
        approved_at=None,
    )
    assert cycle_time(mr) is None


def test_lead_time(sample_mrs):
    # MR 1: first_commit 08:00 Mar 1, merged 14:00 Mar 2 = ~1.25 days
    lt = lead_time(sample_mrs[0])
    assert lt is not None
    assert 1.2 < lt < 1.3


def test_lead_time_always_available(sample_mrs):
    # Lead time only needs first_commit_at + merged_at, both always set
    # MR 4 has no approval but still has merged_at
    lt = lead_time(sample_mrs[3])
    assert lt is not None


def test_median_cycle_time(sample_mrs):
    # 4 of 5 MRs have approved_at set
    mct = median_cycle_time(sample_mrs)
    assert mct is not None
    assert mct > 0


def test_deployment_frequency(sample_mrs):
    # 5 MRs in 2 weeks = 2.5
    freq = deployment_frequency(sample_mrs, weeks=2.0)
    assert freq == 2.5
