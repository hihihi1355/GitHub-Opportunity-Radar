from __future__ import annotations

import json
import sqlite3

from models.repo import RankedRepo


def insert_repo_snapshot(connection: sqlite3.Connection, repo: RankedRepo, report_run_id: int) -> None:
    connection.execute(
        """
        INSERT INTO repo_snapshots (
            report_run_id,
            repo_name,
            url,
            description,
            language,
            stars_total,
            stars_period,
            since,
            fetched_at,
            snapshot_date,
            matched_keywords,
            readme_excerpt,
            summary,
            why_it_matters,
            project_type,
            opportunity_type,
            action_suggestion,
            personal_relevance,
            opportunity_score,
            reason,
            raw_llm_json,
            raw_llm_response,
            normalized_llm_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(repo_name, since, snapshot_date) DO UPDATE SET
            report_run_id = excluded.report_run_id,
            url = excluded.url,
            description = excluded.description,
            language = excluded.language,
            stars_total = excluded.stars_total,
            stars_period = excluded.stars_period,
            fetched_at = excluded.fetched_at,
            matched_keywords = excluded.matched_keywords,
            readme_excerpt = excluded.readme_excerpt,
            summary = excluded.summary,
            why_it_matters = excluded.why_it_matters,
            project_type = excluded.project_type,
            opportunity_type = excluded.opportunity_type,
            action_suggestion = excluded.action_suggestion,
            personal_relevance = excluded.personal_relevance,
            opportunity_score = excluded.opportunity_score,
            reason = excluded.reason,
            raw_llm_json = excluded.raw_llm_json,
            raw_llm_response = excluded.raw_llm_response,
            normalized_llm_json = excluded.normalized_llm_json
        """,
        (
            report_run_id,
            repo.repo_name,
            repo.url,
            repo.description,
            repo.language,
            repo.stars_total,
            repo.stars_period,
            repo.since,
            repo.fetched_at,
            repo.snapshot_date,
            json.dumps(repo.matched_keywords, ensure_ascii=False),
            repo.readme_excerpt,
            repo.summary,
            repo.why_it_matters,
            repo.project_type,
            json.dumps(repo.opportunity_type, ensure_ascii=False),
            repo.action_suggestion,
            repo.personal_relevance,
            repo.opportunity_score,
            repo.reason,
            repo.normalized_llm_json,
            repo.raw_llm_response,
            repo.normalized_llm_json,
        ),
    )
