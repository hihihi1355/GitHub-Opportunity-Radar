from __future__ import annotations

import sqlite3
from pathlib import Path


def get_connection(database_path: Path) -> sqlite3.Connection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(database_path: Path) -> None:
    with get_connection(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS repo_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_run_id INTEGER,
                repo_name TEXT NOT NULL,
                url TEXT NOT NULL,
                description TEXT,
                language TEXT,
                stars_total INTEGER NOT NULL,
                stars_period INTEGER NOT NULL,
                since TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                snapshot_date TEXT,
                matched_keywords TEXT NOT NULL,
                readme_excerpt TEXT,
                summary TEXT NOT NULL,
                why_it_matters TEXT NOT NULL,
                project_type TEXT NOT NULL,
                opportunity_type TEXT NOT NULL,
                action_suggestion TEXT NOT NULL,
                personal_relevance TEXT NOT NULL,
                opportunity_score REAL NOT NULL,
                reason TEXT NOT NULL,
                raw_llm_json TEXT NOT NULL,
                raw_llm_response TEXT,
                normalized_llm_json TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(report_run_id) REFERENCES report_runs(id)
            );

            CREATE TABLE IF NOT EXISTS report_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                since TEXT NOT NULL,
                top_n INTEGER NOT NULL,
                dry_run INTEGER NOT NULL,
                started_at TEXT NOT NULL,
                candidate_count INTEGER NOT NULL,
                matched_count INTEGER NOT NULL,
                analyzed_count INTEGER NOT NULL,
                selected_count INTEGER NOT NULL,
                top_theme TEXT,
                summary_text TEXT,
                status TEXT NOT NULL,
                telegram_message_ids TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        _ensure_repo_snapshot_columns(connection)
        _backfill_snapshot_dates(connection)
        _backfill_llm_columns(connection)
        _deduplicate_repo_snapshots(connection)
        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_repo_snapshots_unique_day
            ON repo_snapshots (repo_name, since, snapshot_date)
            """
        )
        connection.commit()


def _ensure_repo_snapshot_columns(connection: sqlite3.Connection) -> None:
    columns = {row["name"] for row in connection.execute("PRAGMA table_info(repo_snapshots)")}
    if "report_run_id" not in columns:
        connection.execute("ALTER TABLE repo_snapshots ADD COLUMN report_run_id INTEGER")
    if "snapshot_date" not in columns:
        connection.execute("ALTER TABLE repo_snapshots ADD COLUMN snapshot_date TEXT")
    if "raw_llm_response" not in columns:
        connection.execute("ALTER TABLE repo_snapshots ADD COLUMN raw_llm_response TEXT")
    if "normalized_llm_json" not in columns:
        connection.execute("ALTER TABLE repo_snapshots ADD COLUMN normalized_llm_json TEXT")


def _backfill_snapshot_dates(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        UPDATE repo_snapshots
        SET snapshot_date = substr(fetched_at, 1, 10)
        WHERE snapshot_date IS NULL OR snapshot_date = ''
        """
    )


def _backfill_llm_columns(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        UPDATE repo_snapshots
        SET normalized_llm_json = raw_llm_json
        WHERE normalized_llm_json IS NULL OR normalized_llm_json = ''
        """
    )
    connection.execute(
        """
        UPDATE repo_snapshots
        SET raw_llm_response = ''
        WHERE raw_llm_response IS NULL
        """
    )


def _deduplicate_repo_snapshots(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        DELETE FROM repo_snapshots
        WHERE id NOT IN (
            SELECT MAX(id)
            FROM repo_snapshots
            GROUP BY repo_name, since, snapshot_date
        )
        """
    )
