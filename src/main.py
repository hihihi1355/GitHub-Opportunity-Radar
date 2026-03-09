from __future__ import annotations

import argparse
import sys

from config import load_settings
from history_viewer import handle_history_query, is_query_mode
from logging_config import setup_logging
from persistence.db import initialize_database
from pipeline_runner import run_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="GitHub Opportunity Radar MVP")
    parser.add_argument("--since", choices=("daily", "weekly"), default=None)
    parser.add_argument("--top", type=int, default=5, help="Number of ranked repositories in the final report.")
    parser.add_argument("--dry-run", action="store_true", help="Print report locally instead of sending to Telegram.")
    parser.add_argument("--no-llm", action="store_true", help="Skip LLM analysis and use fallback analysis.")
    parser.add_argument("--show-latest-report", action="store_true", help="Show the latest stored report run.")
    parser.add_argument("--show-run", type=int, help="Show one stored report run with its snapshots.")
    parser.add_argument("--list-reports", type=int, help="List recent report runs.")
    parser.add_argument("--show-date", help="Show reports and snapshots for a specific date (YYYY-MM-DD).")
    parser.add_argument("--show-repo", help="Show recent history for a specific repository.")
    parser.add_argument("--days", type=int, default=7, help="History window for repo/date queries.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    settings = load_settings()
    setup_logging(settings.log_level)
    initialize_database(settings.database_path)
    if is_query_mode(args):
        return handle_history_query(args, settings)
    return run_pipeline(
        since=args.since or "daily",
        top_n=args.top,
        dry_run=args.dry_run,
        use_llm=not args.no_llm,
        settings=settings,
    )


if __name__ == "__main__":
    sys.exit(main())
