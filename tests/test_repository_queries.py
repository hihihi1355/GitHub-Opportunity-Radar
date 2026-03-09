from pathlib import Path

from models.repo import RankedRepo
from persistence.db import get_connection, initialize_database
from persistence.repository_queries import (
    get_snapshot_by_repo_and_date,
    get_snapshots_by_run,
    list_recent_snapshots,
    list_snapshots_for_repo,
    list_snapshots_for_date,
)
from persistence.repository_store import insert_repo_snapshot
from utils.time_utils import utc_today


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


def test_repository_queries_deserialize_json_fields(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    initialize_database(db_path)

    with get_connection(db_path) as connection:
        insert_repo_snapshot(connection, build_ranked_repo("acme/demo-agent", utc_today(), ["cloneable", "extensible"]), 101)
        connection.commit()

        snapshot = get_snapshot_by_repo_and_date(connection, "acme/demo-agent", "daily", utc_today())

    assert snapshot is not None
    assert snapshot.matched_keywords == ["agent", "starter"]
    assert snapshot.opportunity_type == ["cloneable", "extensible"]
    assert snapshot.report_run_id == 101


def test_repository_queries_filter_by_run_and_date(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    initialize_database(db_path)
    today = utc_today()

    with get_connection(db_path) as connection:
        insert_repo_snapshot(connection, build_ranked_repo("acme/first", today, ["cloneable"]), 1)
        insert_repo_snapshot(connection, build_ranked_repo("acme/second", today, ["monitor"]), 2)
        connection.commit()

        run_snapshots = get_snapshots_by_run(connection, 1)
        day_snapshots = list_snapshots_for_date(connection, today, since="daily")
        recent_snapshots = list_recent_snapshots(connection, days=7, since="daily")

    assert [item.repo_name for item in run_snapshots] == ["acme/first"]
    assert {item.repo_name for item in day_snapshots} == {"acme/first", "acme/second"}
    assert len(recent_snapshots) == 2


def test_repository_queries_filter_by_repo_history(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    initialize_database(db_path)

    with get_connection(db_path) as connection:
        insert_repo_snapshot(connection, build_ranked_repo("acme/demo-agent", "2099-03-09", ["cloneable"]), 1)
        insert_repo_snapshot(connection, build_ranked_repo("acme/demo-agent", "2099-03-08", ["monitor"]), 2)
        insert_repo_snapshot(connection, build_ranked_repo("acme/other", "2099-03-09", ["monitor"]), 3)
        connection.commit()

        snapshots = list_snapshots_for_repo(connection, "acme/demo-agent", days=30, since="daily")

    assert [item.repo_name for item in snapshots] == ["acme/demo-agent", "acme/demo-agent"]
