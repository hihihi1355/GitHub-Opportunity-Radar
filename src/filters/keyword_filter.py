from __future__ import annotations

from dataclasses import dataclass

from models.repo import RepoCandidate


KEYWORD_WEIGHTS: dict[str, float] = {
    "ai": 1.8,
    "agent": 2.2,
    "llm": 2.0,
    "gpt": 1.8,
    "automation": 2.2,
    "workflow": 1.8,
    "bot": 1.4,
    "rag": 1.8,
    "inference": 1.8,
    "data": 1.2,
    "web3": 1.8,
    "blockchain": 1.8,
    "crypto": 1.8,
    "defi": 1.8,
    "trading": 2.0,
    "quant": 1.8,
    "onchain": 1.8,
    "infra": 1.8,
    "ai agent": 2.8,
    "automation tool": 2.4,
    "agent framework": 2.4,
    "trading bot": 2.3,
    "crypto data": 2.2,
    "web3 infra": 2.5,
    "depin": 2.2,
    "fork": 1.0,
    "template": 1.2,
    "starter": 1.2,
    "boilerplate": 1.4,
    "example": 1.2,
    "demo": 1.3,
    "sdk": 1.0,
    "plugin": 1.5,
    "extension": 1.4,
    "cli": 1.5,
    "self-hosted": 1.3,
    "api": 0.8,
}

NEGATIVE_KEYWORDS: tuple[str, ...] = (
    "awesome list",
    "curated",
    "interview",
    "leetcode",
    "cheatsheet",
    "roadmap",
    "collection",
    "papers",
)

LANGUAGE_BONUS: dict[str, float] = {
    "python": 0.6,
    "typescript": 0.4,
    "javascript": 0.3,
    "rust": 0.5,
    "go": 0.4,
}


@dataclass(slots=True)
class FilterResult:
    passed: bool
    matched_keywords: list[str]
    score: float


def apply_keyword_filter(repo: RepoCandidate) -> FilterResult:
    haystack = " ".join(
        [
            repo.repo_name.lower(),
            (repo.description or "").lower(),
            (repo.language or "").lower(),
        ]
    )
    matched_keywords: list[str] = []
    score = 0.0

    for keyword, weight in KEYWORD_WEIGHTS.items():
        if keyword in haystack:
            matched_keywords.append(keyword)
            score += weight

    for keyword in NEGATIVE_KEYWORDS:
        if keyword in haystack:
            score -= 1.2

    score += LANGUAGE_BONUS.get(repo.language.lower(), 0.0)

    unique_keywords = sorted(set(matched_keywords), key=lambda item: (-KEYWORD_WEIGHTS[item], item))
    passed = score >= 2.0 and bool(unique_keywords)
    return FilterResult(passed=passed, matched_keywords=unique_keywords, score=score)
