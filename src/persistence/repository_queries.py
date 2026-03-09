from __future__ import annotations

import json
import sqlite3

from models.repo import SnapshotRecord


def get_recent_snapshots(connection: sqlite3.Connection, limit: int = 20) -> list[SnapshotRecord]:
    rows = connection.execute(
        """
        SELECT *
        FROM repo_snapshots
        ORDER BY snapshot_date DESC, opportunity_score DESC, stars_period DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [_row_to_snapshot(row) for row in rows]


def get_snapshots_by_run(connection: sqlite3.Connection, report_run_id: int) -> list[SnapshotRecord]:
    rows = connection.execute(
        """
        SELECT *
        FROM repo_snapshots
        WHERE report_run_id = ?
        ORDER BY opportunity_score DESC, stars_period DESC
        """,
        (report_run_id,),
    ).fetchall()
    return [_row_to_snapshot(row) for row in rows]


def get_snapshot_by_repo_and_date(
    connection: sqlite3.Connection,
    repo_name: str,
    since: str,
    snapshot_date: str,
) -> SnapshotRecord | None:
    row = connection.execute(
        """
        SELECT *
        FROM repo_snapshots
        WHERE repo_name = ? AND since = ? AND snapshot_date = ?
        """,
        (repo_name, since, snapshot_date),
    ).fetchone()
    return _row_to_snapshot(row) if row else None


def list_snapshots_for_date(
    connection: sqlite3.Connection,
    snapshot_date: str,
    since: str | None = None,
) -> list[SnapshotRecord]:
    if since:
        rows = connection.execute(
            """
            SELECT *
            FROM repo_snapshots
            WHERE snapshot_date = ? AND since = ?
            ORDER BY opportunity_score DESC, stars_period DESC
            """,
            (snapshot_date, since),
        ).fetchall()
    else:
        rows = connection.execute(
            """
            SELECT *
            FROM repo_snapshots
            WHERE snapshot_date = ?
            ORDER BY opportunity_score DESC, stars_period DESC
            """,
            (snapshot_date,),
        ).fetchall()
    return [_row_to_snapshot(row) for row in rows]


def list_recent_snapshots(
    connection: sqlite3.Connection,
    days: int = 7,
    since: str | None = None,
) -> list[SnapshotRecord]:
    params: list[object] = [days]
    query = """
        SELECT *
        FROM repo_snapshots
        WHERE snapshot_date >= date('now', '-' || ? || ' days')
    """
    if since:
        query += " AND since = ?"
        params.append(since)
    query += " ORDER BY snapshot_date DESC, opportunity_score DESC, stars_period DESC"
    rows = connection.execute(query, tuple(params)).fetchall()
    return [_row_to_snapshot(row) for row in rows]


def list_snapshots_for_repo(
    connection: sqlite3.Connection,
    repo_name: str,
    days: int = 30,
    since: str | None = None,
) -> list[SnapshotRecord]:
    params: list[object] = [repo_name, days]
    query = """
        SELECT *
        FROM repo_snapshots
        WHERE repo_name = ?
          AND snapshot_date >= date('now', '-' || ? || ' days')
    """
    if since:
        query += " AND since = ?"
        params.append(since)
    query += " ORDER BY snapshot_date DESC, opportunity_score DESC, stars_period DESC"
    rows = connection.execute(query, tuple(params)).fetchall()
    return [_row_to_snapshot(row) for row in rows]


def _row_to_snapshot(row: sqlite3.Row) -> SnapshotRecord:
    return SnapshotRecord(
        id=int(row["id"]),
        report_run_id=int(row["report_run_id"]) if row["report_run_id"] is not None else None,
        repo_name=str(row["repo_name"]),
        url=str(row["url"]),
        description=str(row["description"] or ""),
        language=str(row["language"] or "Unknown"),
        stars_total=int(row["stars_total"]),
        stars_period=int(row["stars_period"]),
        since=str(row["since"]),
        fetched_at=str(row["fetched_at"]),
        snapshot_date=str(row["snapshot_date"] or ""),
        matched_keywords=_parse_json_list(row["matched_keywords"]),
        readme_excerpt=str(row["readme_excerpt"] or ""),
        summary=str(row["summary"]),
        why_it_matters=str(row["why_it_matters"]),
        project_type=str(row["project_type"]),
        opportunity_type=_parse_json_list(row["opportunity_type"]),
        action_suggestion=str(row["action_suggestion"]),
        personal_relevance=str(row["personal_relevance"]),
        opportunity_score=float(row["opportunity_score"]),
        reason=str(row["reason"]),
        raw_llm_response=str(row["raw_llm_response"] or ""),
        normalized_llm_json=str(row["normalized_llm_json"] or row["raw_llm_json"] or ""),
    )


def _parse_json_list(value: str | None) -> list[str]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return [item.strip() for item in value.split(",") if item.strip()]
    if isinstance(parsed, list):
        return [str(item).strip() for item in parsed if str(item).strip()]
    if isinstance(parsed, str):
        return [item.strip() for item in parsed.split(",") if item.strip()]
    return []
