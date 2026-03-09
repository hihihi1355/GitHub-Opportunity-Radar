from __future__ import annotations

import json
import sqlite3

from models.report import ReportRunRecord, ReportRunWithSnapshots
from persistence.repository_queries import get_snapshots_by_run


def get_report_run(connection: sqlite3.Connection, report_run_id: int) -> ReportRunRecord | None:
    row = connection.execute(
        """
        SELECT *
        FROM report_runs
        WHERE id = ?
        """,
        (report_run_id,),
    ).fetchone()
    return _row_to_report_run(row) if row else None


def list_report_runs(connection: sqlite3.Connection, limit: int = 20) -> list[ReportRunRecord]:
    rows = connection.execute(
        """
        SELECT *
        FROM report_runs
        ORDER BY started_at DESC, id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [_row_to_report_run(row) for row in rows]


def list_report_runs_for_date(connection: sqlite3.Connection, snapshot_date: str) -> list[ReportRunRecord]:
    rows = connection.execute(
        """
        SELECT *
        FROM report_runs
        WHERE substr(started_at, 1, 10) = ?
        ORDER BY started_at DESC, id DESC
        """,
        (snapshot_date,),
    ).fetchall()
    return [_row_to_report_run(row) for row in rows]


def get_latest_report_run(connection: sqlite3.Connection, since: str | None = None) -> ReportRunRecord | None:
    if since:
        row = connection.execute(
            """
            SELECT *
            FROM report_runs
            WHERE since = ?
            ORDER BY started_at DESC, id DESC
            LIMIT 1
            """,
            (since,),
        ).fetchone()
    else:
        row = connection.execute(
            """
            SELECT *
            FROM report_runs
            ORDER BY started_at DESC, id DESC
            LIMIT 1
            """
        ).fetchone()
    return _row_to_report_run(row) if row else None


def get_report_with_snapshots(connection: sqlite3.Connection, report_run_id: int) -> ReportRunWithSnapshots | None:
    report_run = get_report_run(connection, report_run_id)
    if report_run is None:
        return None
    snapshots = get_snapshots_by_run(connection, report_run_id)
    return ReportRunWithSnapshots(report_run=report_run, snapshots=snapshots)


def _row_to_report_run(row: sqlite3.Row) -> ReportRunRecord:
    return ReportRunRecord(
        id=int(row["id"]),
        since=str(row["since"]),
        top_n=int(row["top_n"]),
        dry_run=bool(row["dry_run"]),
        started_at=str(row["started_at"]),
        candidate_count=int(row["candidate_count"]),
        matched_count=int(row["matched_count"]),
        analyzed_count=int(row["analyzed_count"]),
        selected_count=int(row["selected_count"]),
        top_theme=str(row["top_theme"] or ""),
        summary_text=str(row["summary_text"] or ""),
        status=str(row["status"]),
        telegram_message_ids=_parse_message_ids(row["telegram_message_ids"]),
        created_at=str(row["created_at"] or ""),
    )


def _parse_message_ids(value: str | None) -> list[int]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return []
    if not isinstance(parsed, list):
        return []
    message_ids: list[int] = []
    for item in parsed:
        try:
            message_ids.append(int(item))
        except (TypeError, ValueError):
            continue
    return message_ids
