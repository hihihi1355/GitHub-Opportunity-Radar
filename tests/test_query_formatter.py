from query_formatter import format_daily_panel, format_report_with_snapshots
from models.repo import SnapshotRecord
from models.report import DailyJudgment, ReportRunRecord, ReportRunWithSnapshots


def build_snapshot() -> SnapshotRecord:
    return SnapshotRecord(
        id=1,
        report_run_id=1,
        repo_name="acme/demo",
        url="https://github.com/acme/demo",
        description="Repo description",
        language="Python",
        stars_total=1000,
        stars_period=100,
        since="daily",
        fetched_at="2026-03-09T08:00:00+00:00",
        snapshot_date="2026-03-09",
        matched_keywords=["agent"],
        readme_excerpt="Excerpt",
        summary="Summary",
        why_it_matters="Clear enough to justify attention for builders.",
        project_type="tool",
        opportunity_type=["cloneable"],
        action_suggestion="Do something useful",
        personal_relevance="High",
        opportunity_score=8.0,
        reason="Reason",
        raw_llm_response='{"raw": true}',
        normalized_llm_json='{"normalized": true}',
    )


def test_query_formatter_renders_panel_with_why_fields() -> None:
    snapshot = build_snapshot()
    judgment = DailyJudgment(
        daily_judgment="今日偏向 agent。",
        top_theme="agent",
        theme_trend="rising",
        best_clone_candidate=snapshot,
        clone_candidate_why_selected="命中 cloneable，适合快速做同类变体。",
        best_extension_candidate=None,
        extension_candidate_why_selected="",
        best_contribution_candidate=None,
        contribution_candidate_why_selected="",
        best_content_candidate=None,
        content_candidate_why_selected="",
        best_long_term_watch=None,
        long_term_watch_why_selected="",
    )

    panel = format_daily_panel(judgment)

    assert "Why:" in panel
    assert "命中 cloneable" in panel


def test_report_formatter_handles_empty_why_without_crashing() -> None:
    snapshot = build_snapshot()
    snapshot.opportunity_type = ["monitor"]
    snapshot.opportunity_score = 7.0
    snapshot.stars_period = 80
    report = ReportRunRecord(
        id=1,
        since="daily",
        top_n=3,
        dry_run=True,
        started_at="2026-03-09T08:00:00+00:00",
        candidate_count=10,
        matched_count=5,
        analyzed_count=5,
        selected_count=3,
        top_theme="agent",
        summary_text="summary",
        status="dry_run",
        telegram_message_ids=[],
        created_at="2026-03-09T08:10:00+00:00",
    )
    wrapped = ReportRunWithSnapshots(report_run=report, snapshots=[snapshot])
    judgment = DailyJudgment(
        daily_judgment="今日偏向 agent。",
        top_theme="agent",
        theme_trend="stable",
        best_clone_candidate=None,
        clone_candidate_why_selected="",
        best_extension_candidate=None,
        extension_candidate_why_selected="",
        best_contribution_candidate=None,
        contribution_candidate_why_selected="",
        best_content_candidate=None,
        content_candidate_why_selected="",
        best_long_term_watch=snapshot,
        long_term_watch_why_selected="",
    )

    output = format_report_with_snapshots(wrapped, daily_judgment=judgment)

    assert "Long-term Watch:" in output
    assert "Why: 暂无" in output
