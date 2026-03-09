from pathlib import Path

from models.repo import RankedRepo
from models.report import ReportRun
from persistence.db import get_connection, initialize_database
from persistence.report_queries import (
    get_latest_report_run,
    get_report_run,
    get_report_with_snapshots,
    list_report_runs,
    list_report_runs_for_date,
)
from persistence.report_store import insert_report_run, update_report_run_status
from persistence.repository_store import insert_repo_snapshot


def build_ranked_repo(repo_name: str, snapshot_date: str, opportunity_type: list[str]) -> RankedRepo:
    return RankedRepo(
        repo_name=repo_name,
        owner=repo_name.split("/", 1)[0],
        url=f"https://github.com/{repo_name}",
        description="Builder-friendly repo.",
        language="Python",
        stars_total=1000,
        stars_period=120,
        since="daily",
        fetched_at=f"{snapshot_date}T08:00:00+00:00",
        snapshot_date=snapshot_date,
        matched_keywords=["agent", "starter"],
        readme_excerpt="Starter plugin demo.",
        summary="A useful repo.",
        why_it_matters="It is growing and easy to ship from.",
        project_type="tool",
        opportunity_type=opportunity_type,
        action_suggestion="Build on top of it.",
        personal_relevance="Strong builder fit.",
        opportunity_score=8.0,
        reason="Good fit.",
        raw_llm_response='{"ok": true}',
        normalized_llm_json='{"opportunity_type":["cloneable"]}',
    )


def test_report_queries_return_structured_objects(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    initialize_database(db_path)

    with get_connection(db_path) as connection:
        run_id = insert_report_run(
            connection,
            ReportRun(
                since="daily",
                top_n=5,
                dry_run=True,
                started_at="2026-03-09T08:00:00+00:00",
                candidate_count=10,
                matched_count=6,
                analyzed_count=6,
                selected_count=5,
                top_theme="agent",
                summary_text="summary",
                status="running",
            ),
        )
        insert_repo_snapshot(connection, build_ranked_repo("acme/demo-agent", "2026-03-09", ["cloneable"]), run_id)
        update_report_run_status(
            connection=connection,
            report_run_id=run_id,
            status="dry_run",
            summary_text="final summary",
            top_theme="agent",
            candidate_count=10,
            matched_count=6,
            analyzed_count=6,
            selected_count=5,
            telegram_message_ids=[11, 12],
        )
        connection.commit()

        report_run = get_report_run(connection, run_id)
        latest_run = get_latest_report_run(connection, since="daily")
        report_runs = list_report_runs(connection, limit=5)
        same_day_runs = list_report_runs_for_date(connection, "2026-03-09")
        report_with_snapshots = get_report_with_snapshots(connection, run_id)

    assert report_run is not None
    assert report_run.id == run_id
    assert report_run.telegram_message_ids == [11, 12]
    assert latest_run is not None
    assert latest_run.id == run_id
    assert len(report_runs) == 1
    assert len(same_day_runs) == 1
    assert report_with_snapshots is not None
    assert report_with_snapshots.report_run.id == run_id
    assert [snapshot.repo_name for snapshot in report_with_snapshots.snapshots] == ["acme/demo-agent"]
