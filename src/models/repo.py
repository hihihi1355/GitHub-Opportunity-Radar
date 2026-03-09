from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class RepoCandidate:
    repo_name: str
    owner: str
    url: str
    description: str
    language: str
    stars_total: int
    stars_period: int
    since: str
    fetched_at: str
    snapshot_date: str
    matched_keywords: list[str] = field(default_factory=list)
    readme_excerpt: str = ""


@dataclass(slots=True)
class RankedRepo:
    repo_name: str
    owner: str
    url: str
    description: str
    language: str
    stars_total: int
    stars_period: int
    since: str
    fetched_at: str
    snapshot_date: str
    matched_keywords: list[str]
    readme_excerpt: str
    summary: str
    why_it_matters: str
    project_type: str
    opportunity_type: list[str]
    action_suggestion: str
    personal_relevance: str
    opportunity_score: float
    reason: str
    raw_llm_response: str
    normalized_llm_json: str


@dataclass(slots=True)
class SnapshotRecord:
    id: int
    report_run_id: int | None
    repo_name: str
    url: str
    description: str
    language: str
    stars_total: int
    stars_period: int
    since: str
    fetched_at: str
    snapshot_date: str
    matched_keywords: list[str]
    readme_excerpt: str
    summary: str
    why_it_matters: str
    project_type: str
    opportunity_type: list[str]
    action_suggestion: str
    personal_relevance: str
    opportunity_score: float
    reason: str
    raw_llm_response: str
    normalized_llm_json: str
