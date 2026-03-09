from __future__ import annotations

from models.report import DailyJudgment, ReportRunRecord, ReportRunWithSnapshots
from models.repo import SnapshotRecord


def format_report_run(report_run: ReportRunRecord) -> str:
    lines = [
        f"Report Run #{report_run.id}",
        f"since: {report_run.since}",
        f"started_at: {report_run.started_at}",
        f"status: {report_run.status}",
        f"top_n: {report_run.top_n}",
        f"candidate_count: {report_run.candidate_count}",
        f"matched_count: {report_run.matched_count}",
        f"analyzed_count: {report_run.analyzed_count}",
        f"selected_count: {report_run.selected_count}",
        f"top_theme: {report_run.top_theme or 'N/A'}",
        f"summary: {report_run.summary_text or 'N/A'}",
        f"telegram_message_ids: {report_run.telegram_message_ids or []}",
    ]
    return "\n".join(lines)


def format_report_run_list(report_runs: list[ReportRunRecord]) -> str:
    if not report_runs:
        return "No report runs found."

    lines = ["Recent Report Runs"]
    for report_run in report_runs:
        lines.append(
            f"- #{report_run.id} | {report_run.started_at} | since={report_run.since} | "
            f"status={report_run.status} | top_theme={report_run.top_theme or 'N/A'} | "
            f"selected={report_run.selected_count}"
        )
    return "\n".join(lines)


def format_report_with_snapshots(
    report_with_snapshots: ReportRunWithSnapshots,
    daily_judgment: DailyJudgment | None = None,
) -> str:
    report_text = format_report_run(report_with_snapshots.report_run)
    snapshot_text = format_snapshot_list(report_with_snapshots.snapshots)
    panel_text = format_daily_panel(daily_judgment) if daily_judgment else ""
    if panel_text:
        return f"{report_text}\n\nPanel\n{panel_text}\n\nSnapshots\n{snapshot_text}"
    return f"{report_text}\n\nSnapshots\n{snapshot_text}"


def format_snapshot_list(snapshots: list[SnapshotRecord]) -> str:
    if not snapshots:
        return "No snapshots found."

    lines: list[str] = []
    for snapshot in snapshots:
        lines.append(
            f"- {snapshot.repo_name} | date={snapshot.snapshot_date} | since={snapshot.since} | "
            f"score={snapshot.opportunity_score:.1f} | stars_period={snapshot.stars_period} | "
            f"project_type={snapshot.project_type} | opportunity_type={', '.join(snapshot.opportunity_type) or 'N/A'}"
        )
        lines.append(f"  summary: {snapshot.summary}")
        lines.append(f"  matched_keywords: {', '.join(snapshot.matched_keywords) or 'N/A'}")
    return "\n".join(lines)


def format_repo_history(repo_name: str, snapshots: list[SnapshotRecord], days: int) -> str:
    header = f"Repo History | {repo_name} | last {days} days"
    if not snapshots:
        return f"{header}\nNo snapshots found."
    return f"{header}\n{format_snapshot_list(snapshots)}"


def format_date_overview(
    snapshot_date: str,
    report_runs: list[ReportRunRecord],
    snapshots: list[SnapshotRecord],
) -> str:
    lines = [f"Date Overview | {snapshot_date}", "", format_report_run_list(report_runs), "", "Snapshots", format_snapshot_list(snapshots)]
    return "\n".join(lines)


def format_daily_panel(daily_judgment: DailyJudgment) -> str:
    lines = [
        f"Top Theme: {daily_judgment.top_theme} ({daily_judgment.theme_trend})",
        f"Clone Candidate: {_format_candidate_with_why(daily_judgment.best_clone_candidate, daily_judgment.clone_candidate_why_selected)}",
        f"Extension Candidate: {_format_candidate_with_why(daily_judgment.best_extension_candidate, daily_judgment.extension_candidate_why_selected)}",
        f"Contribution Candidate: {_format_candidate_with_why(daily_judgment.best_contribution_candidate, daily_judgment.contribution_candidate_why_selected)}",
        f"Content Candidate: {_format_candidate_with_why(daily_judgment.best_content_candidate, daily_judgment.content_candidate_why_selected)}",
        f"Long-term Watch: {_format_candidate_with_why(daily_judgment.best_long_term_watch, daily_judgment.long_term_watch_why_selected)}",
        f"Judgment: {daily_judgment.daily_judgment}",
    ]
    return "\n".join(lines)


def _format_candidate_with_why(snapshot: SnapshotRecord | None, why_selected: str) -> str:
    repo_name = snapshot.repo_name if snapshot else "暂无"
    why_text = why_selected or "暂无"
    return f"{repo_name} | Why: {why_text}"
