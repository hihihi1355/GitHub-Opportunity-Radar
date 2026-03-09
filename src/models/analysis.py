from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class OpportunityAnalysis:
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
