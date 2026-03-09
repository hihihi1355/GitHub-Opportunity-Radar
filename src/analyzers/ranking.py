from __future__ import annotations

from models.repo import RankedRepo


def rank_repositories(repositories: list[RankedRepo], top_n: int) -> list[RankedRepo]:
    ranked = sorted(
        repositories,
        key=lambda item: (item.opportunity_score, item.stars_period, item.stars_total),
        reverse=True,
    )
    return ranked[:top_n]
