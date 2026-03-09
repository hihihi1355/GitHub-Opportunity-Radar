from analyzers.daily_judgment import build_daily_judgment
from models.repo import SnapshotRecord


def build_snapshot(
    repo_name: str,
    *,
    matched_keywords: list[str],
    opportunity_type: list[str],
    project_type: str,
    score: float,
    stars_period: int,
    snapshot_date: str = "2026-03-09",
) -> SnapshotRecord:
    return SnapshotRecord(
        id=1,
        report_run_id=1,
        repo_name=repo_name,
        url=f"https://github.com/{repo_name}",
        description="Repo description",
        language="Python",
        stars_total=1000,
        stars_period=stars_period,
        since="daily",
        fetched_at=f"{snapshot_date}T08:00:00+00:00",
        snapshot_date=snapshot_date,
        matched_keywords=matched_keywords,
        readme_excerpt="Excerpt",
        summary="Summary",
        why_it_matters="Clear enough to justify attention for builders.",
        project_type=project_type,
        opportunity_type=opportunity_type,
        action_suggestion="Do something useful",
        personal_relevance="High",
        opportunity_score=score,
        reason="Reason",
        raw_llm_response='{"raw": true}',
        normalized_llm_json='{"normalized": true}',
    )


def test_daily_judgment_picks_expected_candidates() -> None:
    today = [
        build_snapshot(
            "acme/clone-me",
            matched_keywords=["agent", "automation"],
            opportunity_type=["cloneable"],
            project_type="tool",
            score=8.8,
            stars_period=200,
        ),
        build_snapshot(
            "acme/extend-me",
            matched_keywords=["agent", "sdk"],
            opportunity_type=["extensible"],
            project_type="framework",
            score=8.4,
            stars_period=170,
        ),
        build_snapshot(
            "acme/contribute-me",
            matched_keywords=["agent", "docs"],
            opportunity_type=["contributable"],
            project_type="tool",
            score=7.9,
            stars_period=150,
        ),
        build_snapshot(
            "acme/write-about-me",
            matched_keywords=["agent", "llm"],
            opportunity_type=["content-worthy"],
            project_type="application",
            score=8.1,
            stars_period=180,
        ),
        build_snapshot(
            "acme/watch-me",
            matched_keywords=["infra", "agent"],
            opportunity_type=["monitor"],
            project_type="infrastructure",
            score=7.0,
            stars_period=90,
        ),
    ]
    recent = today + [
        build_snapshot(
            "acme/watch-me",
            matched_keywords=["infra", "agent"],
            opportunity_type=["monitor"],
            project_type="infrastructure",
            score=6.8,
            stars_period=70,
            snapshot_date="2026-03-08",
        )
    ]

    judgment = build_daily_judgment(today, recent)

    assert judgment.top_theme
    assert judgment.theme_trend in {"rising", "stable", "cooling"}
    assert judgment.best_clone_candidate is not None
    assert judgment.best_clone_candidate.repo_name == "acme/clone-me"
    assert "cloneable" in judgment.clone_candidate_why_selected
    assert judgment.best_extension_candidate is not None
    assert judgment.best_extension_candidate.repo_name == "acme/extend-me"
    assert judgment.extension_candidate_why_selected
    assert judgment.best_contribution_candidate is not None
    assert judgment.best_contribution_candidate.repo_name == "acme/contribute-me"
    assert judgment.contribution_candidate_why_selected
    assert judgment.best_content_candidate is not None
    assert judgment.best_content_candidate.repo_name == "acme/write-about-me"
    assert judgment.content_candidate_why_selected
    assert judgment.best_long_term_watch is not None
    assert judgment.best_long_term_watch.repo_name == "acme/watch-me"
    assert judgment.long_term_watch_why_selected


def test_daily_judgment_marks_rising_theme_from_recent_window() -> None:
    today = [
        build_snapshot(
            "acme/agent-one",
            matched_keywords=["agent"],
            opportunity_type=["content-worthy"],
            project_type="application",
            score=8.0,
            stars_period=120,
            snapshot_date="2026-03-09",
        ),
        build_snapshot(
            "acme/agent-two",
            matched_keywords=["agent"],
            opportunity_type=["cloneable"],
            project_type="tool",
            score=7.9,
            stars_period=110,
            snapshot_date="2026-03-09",
        ),
    ]
    recent = today + [
        build_snapshot("acme/agent-three", matched_keywords=["agent"], opportunity_type=["monitor"], project_type="tool", score=7.0, stars_period=90, snapshot_date="2026-03-08"),
        build_snapshot("acme/agent-four", matched_keywords=["agent"], opportunity_type=["monitor"], project_type="tool", score=6.9, stars_period=80, snapshot_date="2026-03-07"),
        build_snapshot("acme/infra-old", matched_keywords=["infra"], opportunity_type=["monitor"], project_type="infrastructure", score=6.5, stars_period=60, snapshot_date="2026-03-06"),
        build_snapshot("acme/infra-older", matched_keywords=["infra"], opportunity_type=["monitor"], project_type="infrastructure", score=6.4, stars_period=55, snapshot_date="2026-03-05"),
        build_snapshot("acme/infra-oldest", matched_keywords=["infra"], opportunity_type=["monitor"], project_type="infrastructure", score=6.2, stars_period=50, snapshot_date="2026-03-04"),
    ]

    judgment = build_daily_judgment(today, recent)

    assert judgment.top_theme == "agent"
    assert judgment.theme_trend == "rising"


def test_long_term_watch_avoids_reusing_fork_and_content_pick() -> None:
    today = [
        build_snapshot(
            "acme/fork-and-content",
            matched_keywords=["agent"],
            opportunity_type=["cloneable", "content-worthy", "monitor"],
            project_type="application",
            score=9.0,
            stars_period=200,
            snapshot_date="2026-03-09",
        ),
        build_snapshot(
            "acme/repeated-infra",
            matched_keywords=["infra"],
            opportunity_type=["monitor"],
            project_type="infrastructure",
            score=7.2,
            stars_period=90,
            snapshot_date="2026-03-09",
        ),
    ]
    recent = today + [
        build_snapshot(
            "acme/repeated-infra",
            matched_keywords=["infra"],
            opportunity_type=["monitor"],
            project_type="infrastructure",
            score=7.0,
            stars_period=85,
            snapshot_date="2026-03-08",
        ),
        build_snapshot(
            "acme/repeated-infra",
            matched_keywords=["infra"],
            opportunity_type=["monitor"],
            project_type="infrastructure",
            score=6.8,
            stars_period=80,
            snapshot_date="2026-03-07",
        ),
    ]

    judgment = build_daily_judgment(today, recent)

    assert judgment.best_clone_candidate is not None
    assert judgment.best_content_candidate is None
    assert judgment.content_candidate_why_selected == ""
    assert judgment.best_long_term_watch is not None
    assert judgment.best_long_term_watch.repo_name == "acme/repeated-infra"
    assert judgment.best_long_term_watch.repo_name != judgment.best_clone_candidate.repo_name


def test_candidate_assignment_deduplicates_primary_slots() -> None:
    today = [
        build_snapshot(
            "acme/all-in-one",
            matched_keywords=["agent", "sdk", "docs"],
            opportunity_type=["cloneable", "extensible", "contributable", "content-worthy", "monitor"],
            project_type="tool",
            score=9.2,
            stars_period=220,
        ),
        build_snapshot(
            "acme/backup-extension",
            matched_keywords=["sdk", "plugin"],
            opportunity_type=["extensible"],
            project_type="framework",
            score=8.0,
            stars_period=160,
        ),
        build_snapshot(
            "acme/backup-contribution",
            matched_keywords=["docs"],
            opportunity_type=["contributable"],
            project_type="tool",
            score=7.7,
            stars_period=120,
        ),
        build_snapshot(
            "acme/backup-content",
            matched_keywords=["llm"],
            opportunity_type=["content-worthy"],
            project_type="application",
            score=7.8,
            stars_period=140,
        ),
    ]

    judgment = build_daily_judgment(today, today)

    assert judgment.best_clone_candidate is not None
    assert judgment.best_clone_candidate.repo_name == "acme/all-in-one"
    assert judgment.best_extension_candidate is not None
    assert judgment.best_extension_candidate.repo_name == "acme/backup-extension"
    assert judgment.best_contribution_candidate is not None
    assert judgment.best_contribution_candidate.repo_name == "acme/backup-contribution"
    assert judgment.best_content_candidate is not None
    assert judgment.best_content_candidate.repo_name == "acme/backup-content"
    assert judgment.best_clone_candidate.repo_name != judgment.best_extension_candidate.repo_name
    assert judgment.extension_candidate_why_selected
    assert judgment.contribution_candidate_why_selected
    assert judgment.content_candidate_why_selected


def test_daily_judgment_gracefully_handles_missing_candidate_types() -> None:
    today = [
        build_snapshot(
            "acme/only-watch",
            matched_keywords=["infra"],
            opportunity_type=["monitor"],
            project_type="infrastructure",
            score=6.5,
            stars_period=60,
        )
    ]

    judgment = build_daily_judgment(today, today)

    assert judgment.best_clone_candidate is None
    assert judgment.clone_candidate_why_selected == ""
    assert judgment.best_extension_candidate is None
    assert judgment.extension_candidate_why_selected == ""
    assert judgment.best_contribution_candidate is None
    assert judgment.contribution_candidate_why_selected == ""
    assert judgment.best_content_candidate is None
    assert judgment.content_candidate_why_selected == ""
    assert judgment.best_long_term_watch is not None
    assert judgment.long_term_watch_why_selected
