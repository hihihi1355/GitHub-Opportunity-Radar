from __future__ import annotations

import argparse
import sys

from analyzers.daily_judgment import build_daily_judgment
from config import Settings
from persistence.db import get_connection
from persistence.report_queries import (
    get_latest_report_run,
    get_report_with_snapshots,
    list_report_runs,
    list_report_runs_for_date,
)
from persistence.repository_queries import list_recent_snapshots, list_snapshots_for_date, list_snapshots_for_repo
from query_formatter import (
    format_date_overview,
    format_repo_history,
    format_report_run_list,
    format_report_with_snapshots,
    format_snapshot_list,
)


def handle_history_query(args: argparse.Namespace, settings: Settings) -> int:
    with get_connection(settings.database_path) as connection:
        if args.show_latest_report:
            latest_run = get_latest_report_run(connection, since=args.since)
            if latest_run is None:
                _safe_print("No report runs found.")
                return 0
            report_with_snapshots = get_report_with_snapshots(connection, latest_run.id)
            if report_with_snapshots is None:
                _safe_print("No report data found.")
                return 0
            recent_snapshots = list_recent_snapshots(connection, days=args.days, since=report_with_snapshots.report_run.since)
            daily_judgment = build_daily_judgment(report_with_snapshots.snapshots, recent_snapshots)
            _safe_print(format_report_with_snapshots(report_with_snapshots, daily_judgment=daily_judgment))
            return 0

        if args.show_run is not None:
            report_with_snapshots = get_report_with_snapshots(connection, args.show_run)
            if report_with_snapshots is None:
                _safe_print(f"Report run #{args.show_run} not found.")
                return 0
            recent_snapshots = list_recent_snapshots(connection, days=args.days, since=report_with_snapshots.report_run.since)
            daily_judgment = build_daily_judgment(report_with_snapshots.snapshots, recent_snapshots)
            _safe_print(format_report_with_snapshots(report_with_snapshots, daily_judgment=daily_judgment))
            return 0

        if args.list_reports is not None:
            _safe_print(format_report_run_list(list_report_runs(connection, limit=args.list_reports)))
            return 0

        if args.show_date:
            report_runs = list_report_runs_for_date(connection, args.show_date)
            snapshots = list_snapshots_for_date(connection, args.show_date, since=args.since)
            _safe_print(format_date_overview(args.show_date, report_runs, snapshots))
            return 0

        if args.show_repo:
            snapshots = list_snapshots_for_repo(
                connection,
                repo_name=args.show_repo,
                days=args.days,
                since=args.since,
            )
            _safe_print(format_repo_history(args.show_repo, snapshots, args.days))
            return 0

        snapshots = list_recent_snapshots(connection, days=args.days, since=args.since)
        _safe_print(format_snapshot_list(snapshots))
        return 0


def is_query_mode(args: argparse.Namespace) -> bool:
    return any(
        [
            args.show_latest_report,
            args.show_run is not None,
            args.list_reports is not None,
            bool(args.show_date),
            bool(args.show_repo),
        ]
    )


def _safe_print(text: str) -> None:
    sys.stdout.buffer.write((text + "\n").encode("utf-8", errors="replace"))
