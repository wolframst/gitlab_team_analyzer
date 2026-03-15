"""Tests for sustainability metrics."""

from team_analyzer.metrics.sustainability import (
    pr_size,
    median_pr_size,
    lines_of_code,
    adjusted_lines_of_code,
    review_turnaround,
    median_review_turnaround,
)


def test_pr_size(sample_mrs):
    assert pr_size(sample_mrs[0]) == 100  # 80 + 20


def test_median_pr_size(sample_mrs):
    # Sizes: 100, 40, 350, 3500, 20 -> median = 100
    med = median_pr_size(sample_mrs)
    assert med == 100.0


def test_lines_of_code(sample_mrs):
    total = sum(mr.additions + mr.deletions for mr in sample_mrs)
    assert lines_of_code(sample_mrs) == total


def test_adjusted_loc_excludes_outliers():
    """With enough data points, the IQR filter excludes extreme outliers."""
    from team_analyzer.models import MergeRequestData

    def _mr(additions: int, deletions: int = 0) -> MergeRequestData:
        return MergeRequestData(
            iid=0, project_id=100, title="x", author="a", state="merged",
            created_at="2026-03-01T10:00:00+00:00",
            merged_at="2026-03-02T10:00:00+00:00",
            additions=additions, deletions=deletions,
        )

    # 8 normal MRs (~100 lines) and 1 extreme outlier (5000 lines)
    mrs = [_mr(50, 50) for _ in range(8)] + [_mr(4000, 1000)]
    raw = lines_of_code(mrs)
    adj = adjusted_lines_of_code(mrs)
    assert adj < raw
    # The 5000-line MR should be excluded
    assert adj == 800  # 8 * 100


def test_review_turnaround(sample_mrs):
    # MR 1: created 10:00 Mar 1, merged 14:00 Mar 2 = ~1.17 days
    rt = review_turnaround(sample_mrs[0])
    assert rt is not None
    assert 1.1 < rt < 1.2


def test_median_review_turnaround(sample_mrs):
    mrt = median_review_turnaround(sample_mrs)
    assert mrt is not None
    assert mrt > 0
