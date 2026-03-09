from __future__ import annotations

import json
import sqlite3
from typing import Sequence

from models.report import ReportRun


def insert_report_run(connection: sqlite3.Connection, report_run: ReportRun) -> int:
    cursor = connection.execute(
        """
        INSERT INTO report_runs (
            since,
            top_n,
            dry_run,
            started_at,
            candidate_count,
            matched_count,
            analyzed_count,
            selected_count,
            top_theme,
            summary_text,
            status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            report_run.since,
            report_run.top_n,
            int(report_run.dry_run),
            report_run.started_at,
            report_run.candidate_count,
            report_run.matched_count,
            report_run.analyzed_count,
            report_run.selected_count,
            report_run.top_theme,
            report_run.summary_text,
            report_run.status,
        ),
    )
    return int(cursor.lastrowid)


def update_report_run_status(
    connection: sqlite3.Connection,
    report_run_id: int,
    status: str,
    summary_text: str,
    top_theme: str,
    candidate_count: int,
    matched_count: int,
    analyzed_count: int,
    selected_count: int,
    telegram_message_ids: Sequence[int] | None = None,
) -> None:
    connection.execute(
        """
        UPDATE report_runs
        SET
            status = ?,
            summary_text = ?,
            top_theme = ?,
            candidate_count = ?,
            matched_count = ?,
            analyzed_count = ?,
            selected_count = ?,
            telegram_message_ids = ?
        WHERE id = ?
        """,
        (
            status,
            summary_text,
            top_theme,
            candidate_count,
            matched_count,
            analyzed_count,
            selected_count,
            json.dumps(list(telegram_message_ids or []), ensure_ascii=False),
            report_run_id,
        ),
    )
