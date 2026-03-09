from delivery.telegram_report_builder import build_report_messages
from models.repo import RankedRepo
from models.report import DailyJudgment


def build_ranked_repo() -> RankedRepo:
    return RankedRepo(
        repo_name="acme/demo-agent",
        owner="acme",
        url="https://github.com/acme/demo-agent",
        description="Builder-friendly repo.",
        language="Python",
        stars_total=1000,
        stars_period=120,
        since="daily",
        fetched_at="2026-03-09T08:00:00+00:00",
        snapshot_date="2026-03-09",
        matched_keywords=["agent", "starter"],
        readme_excerpt="Starter plugin demo.",
        summary="A useful repo.",
        why_it_matters="It is growing and easy to ship from.",
        project_type="tool",
        opportunity_type=["cloneable", "content-worthy"],
        action_suggestion="Build on top of it.",
        personal_relevance="Strong builder fit.",
        opportunity_score=8.0,
        reason="Good fit.",
        raw_llm_response='{"ok": true}',
        normalized_llm_json='{"opportunity_type":["cloneable"]}',
    )


def test_report_builder_renders_structured_header() -> None:
    repositories = [build_ranked_repo()]
    judgment = DailyJudgment(
        daily_judgment="今日偏向 agent 工具，适合先做 fork 和内容跟进。",
        top_theme="agent",
        theme_trend="rising",
        best_clone_candidate=None,
        clone_candidate_why_selected="",
        best_extension_candidate=None,
        extension_candidate_why_selected="",
        best_contribution_candidate=None,
        contribution_candidate_why_selected="",
        best_content_candidate=None,
        content_candidate_why_selected="",
        best_long_term_watch=None,
        long_term_watch_why_selected="",
    )

    messages, top_theme, summary_text = build_report_messages(repositories, "daily", daily_judgment=judgment)

    assert top_theme == "agent"
    assert summary_text == "今日偏向 agent 工具，适合先做 fork 和内容跟进。"
    assert "Top Theme" in messages[0]
    assert "Clone Candidate" in messages[0]
    assert "Why：" in messages[0]
    assert "Extension Candidate" in messages[0]
    assert "Contribution Candidate" in messages[0]
    assert "Content Candidate" in messages[0]
    assert "Long-term Watch" in messages[0]
    assert "Judgment" in messages[0]
