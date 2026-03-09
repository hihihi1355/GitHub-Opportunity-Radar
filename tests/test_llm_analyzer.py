import pytest
from pathlib import Path

from analyzers.llm_analyzer import _parse_analysis_json, analyze_repository
from config import Settings
from models.repo import RepoCandidate


def build_repo() -> RepoCandidate:
    return RepoCandidate(
        repo_name="acme/demo-agent",
        owner="acme",
        url="https://github.com/acme/demo-agent",
        description="AI agent starter for automated workflows.",
        language="Python",
        stars_total=1200,
        stars_period=180,
        since="daily",
        fetched_at="2026-03-09T00:00:00+00:00",
        snapshot_date="2026-03-09",
        matched_keywords=["agent", "automation", "starter"],
    )


def build_settings() -> Settings:
    return Settings(
        project_root=Path("."),
        database_path=Path("data/radar.db"),
        prompt_path=Path("src/prompts/opportunity_analysis.txt"),
        log_level="INFO",
        request_timeout=20,
        max_readme_chars=12000,
        max_readme_excerpt_chars=3500,
        telegram_bot_token=None,
        telegram_chat_id=None,
        llm_api_key=None,
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
        llm_timeout=60,
        github_token=None,
    )


def test_parse_analysis_json_normalizes_string_labels() -> None:
    payload = _parse_analysis_json(
        """
        {
          "summary": "A starter repo.",
          "why_it_matters": "Good builder fit.",
          "project_type": "tool",
          "opportunity_type": "cloneable, extensible",
          "action_suggestion": "Ship a niche fork.",
          "personal_relevance": "Strong fit.",
          "opportunity_score": 8.2,
          "reason": "Builder-friendly."
        }
        """
    )

    assert payload["opportunity_type"] == ["cloneable", "extensible"]


def test_parse_analysis_json_raises_for_invalid_json() -> None:
    with pytest.raises(Exception):
        _parse_analysis_json("not-json")


def test_analyze_repository_falls_back_without_llm() -> None:
    analysis = analyze_repository(
        repo=build_repo(),
        readme_excerpt="Starter template with plugin support and workflow examples.",
        settings=build_settings(),
        use_llm=False,
    )

    assert isinstance(analysis.opportunity_type, list)
    assert analysis.opportunity_type
    assert analysis.opportunity_score >= 1.0
    assert analysis.raw_llm_response
    assert "\"opportunity_type\"" in analysis.normalized_llm_json


def test_parse_analysis_json_normalizes_array_labels() -> None:
    payload = _parse_analysis_json(
        """
        {
          "summary": "A starter repo.",
          "why_it_matters": "Good builder fit.",
          "project_type": "tool",
          "opportunity_type": ["cloneable", "content-worthy"],
          "action_suggestion": "Ship a niche fork.",
          "personal_relevance": "Strong fit.",
          "opportunity_score": 8.2,
          "reason": "Builder-friendly."
        }
        """
    )

    assert payload["opportunity_type"] == ["cloneable", "content-worthy"]
