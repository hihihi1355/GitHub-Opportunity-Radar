from __future__ import annotations

from collections import Counter

from models.repo import SnapshotRecord


def get_top_keywords_for_day(snapshots: list[SnapshotRecord], limit: int = 5) -> list[tuple[str, int]]:
    counter: Counter[str] = Counter()
    for snapshot in snapshots:
        counter.update(snapshot.matched_keywords)
    return counter.most_common(limit)


def get_top_project_types_for_day(snapshots: list[SnapshotRecord], limit: int = 5) -> list[tuple[str, int]]:
    counter = Counter(snapshot.project_type for snapshot in snapshots if snapshot.project_type)
    return counter.most_common(limit)


def get_best_repos_for_day(snapshots: list[SnapshotRecord], limit: int = 5) -> list[SnapshotRecord]:
    return sorted(
        snapshots,
        key=lambda item: (item.opportunity_score, item.stars_period, item.stars_total),
        reverse=True,
    )[:limit]


def get_recent_theme_distribution(
    snapshots: list[SnapshotRecord],
    limit: int = 5,
) -> list[tuple[str, int]]:
    counter: Counter[str] = Counter()
    for snapshot in snapshots:
        counter.update(snapshot.matched_keywords[:3])
    return counter.most_common(limit)
