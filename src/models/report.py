from __future__ import annotations

from dataclasses import dataclass

from models.repo import SnapshotRecord


@dataclass(slots=True)
class ReportRun:
    since: str
    top_n: int
    dry_run: bool
    started_at: str
    candidate_count: int
    matched_count: int
    analyzed_count: int
    selected_count: int
    top_theme: str
    summary_text: str
    status: str


@dataclass(slots=True)
class ReportRunRecord:
    id: int
    since: str
    top_n: int
    dry_run: bool
    started_at: str
    candidate_count: int
    matched_count: int
    analyzed_count: int
    selected_count: int
    top_theme: str
    summary_text: str
    status: str
    telegram_message_ids: list[int]
    created_at: str


@dataclass(slots=True)
class ReportRunWithSnapshots:
    report_run: ReportRunRecord
    snapshots: list[SnapshotRecord]


@dataclass(slots=True)
class DailyJudgment:
    daily_judgment: str
    top_theme: str
    theme_trend: str
    best_clone_candidate: SnapshotRecord | None
    clone_candidate_why_selected: str
    best_extension_candidate: SnapshotRecord | None
    extension_candidate_why_selected: str
    best_contribution_candidate: SnapshotRecord | None
    contribution_candidate_why_selected: str
    best_content_candidate: SnapshotRecord | None
    content_candidate_why_selected: str
    best_long_term_watch: SnapshotRecord | None
    long_term_watch_why_selected: str
