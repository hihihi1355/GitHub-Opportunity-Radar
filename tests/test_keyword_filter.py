from filters.keyword_filter import apply_keyword_filter
from models.repo import RepoCandidate


def build_repo(repo_name: str, description: str, language: str = "Python") -> RepoCandidate:
    return RepoCandidate(
        repo_name=repo_name,
        owner=repo_name.split("/", 1)[0],
        url=f"https://github.com/{repo_name}",
        description=description,
        language=language,
        stars_total=1000,
        stars_period=120,
        since="daily",
        fetched_at="2026-03-09T00:00:00+00:00",
        snapshot_date="2026-03-09",
    )


def test_filter_passes_builder_friendly_repo() -> None:
    repo = build_repo(
        "acme/agent-starter",
        "AI agent starter template with plugin system, demo app, and self-hosted workflow CLI.",
    )

    result = apply_keyword_filter(repo)

    assert result.passed is True
    assert "agent" in result.matched_keywords
    assert "starter" in result.matched_keywords
    assert result.score > 4.0


def test_filter_penalizes_low_opportunity_collections() -> None:
    repo = build_repo(
        "acme/awesome-ai-roadmap",
        "Curated awesome list, roadmap, interview notes, and papers collection for AI.",
    )

    result = apply_keyword_filter(repo)

    assert result.passed is False
    assert result.score < 2.0
