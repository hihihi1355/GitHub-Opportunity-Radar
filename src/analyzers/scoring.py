from __future__ import annotations

from models.analysis import OpportunityAnalysis
from models.repo import RepoCandidate


def score_repository(repo: RepoCandidate, analysis: OpportunityAnalysis) -> float:
    relevance_score = min(len(repo.matched_keywords) * 0.7, 3.0)

    builder_score = 0.0
    if analysis.project_type in {"tool", "application"}:
        builder_score += 1.2
    if any(tag in analysis.opportunity_type for tag in ("cloneable", "extensible")):
        builder_score += 0.8

    extension_score = 0.0
    if "extensible" in analysis.opportunity_type:
        extension_score += 1.2
    if "cloneable" in analysis.opportunity_type:
        extension_score += 0.8

    contribution_or_content_score = 0.0
    if "contributable" in analysis.opportunity_type:
        contribution_or_content_score += 0.7
    if "content-worthy" in analysis.opportunity_type:
        contribution_or_content_score += 0.8

    momentum_score = min(repo.stars_period / 300, 1.5)
    llm_adjustment = max(min((analysis.opportunity_score - 5.0) * 0.35, 1.2), -1.0)

    total = relevance_score + builder_score + extension_score + contribution_or_content_score + momentum_score + llm_adjustment
    total = max(1.0, min(total, 10.0))
    return round(total, 1)
