from __future__ import annotations

import logging
import sys

from analyzers.daily_judgment import build_daily_judgment
from analyzers.history_aggregator import (
    get_best_repos_for_day,
    get_recent_theme_distribution,
    get_top_keywords_for_day,
    get_top_project_types_for_day,
)
from analyzers.llm_analyzer import analyze_repository
from analyzers.ranking import rank_repositories
from analyzers.scoring import score_repository
from config import Settings
from delivery.telegram_report_builder import build_report_messages
from delivery.telegram_sender import send_telegram_messages
from filters.keyword_filter import apply_keyword_filter
from models.repo import RankedRepo
from models.report import ReportRun
from persistence.db import get_connection
from persistence.repository_queries import get_snapshots_by_run, list_recent_snapshots
from persistence.report_store import insert_report_run, update_report_run_status
from persistence.repository_store import insert_repo_snapshot
from processors.readme_cleaner import build_readme_excerpt, clean_readme
from scrapers.readme_fetcher import fetch_readme
from scrapers.trending_scraper import fetch_trending_repositories
from utils.http import build_session
from utils.time_utils import utc_now_iso

logger = logging.getLogger(__name__)


def run_pipeline(*, since: str, top_n: int, dry_run: bool, use_llm: bool, settings: Settings) -> int:
    session = build_session(settings.github_token)
    started_at = utc_now_iso()

    try:
        candidates = fetch_trending_repositories(
            session=session,
            since=since,
            limit=max(top_n * 4, 20),
            timeout=settings.request_timeout,
        )
    except Exception as exc:
        logger.exception("Failed to fetch trending repositories: %s", exc)
        return 1

    analyzed_repositories: list[RankedRepo] = []
    matched_count = 0

    with get_connection(settings.database_path) as connection:
        report_run_id = insert_report_run(
            connection,
            ReportRun(
                since=since,
                top_n=top_n,
                dry_run=dry_run,
                started_at=started_at,
                candidate_count=len(candidates),
                matched_count=0,
                analyzed_count=0,
                selected_count=0,
                top_theme="",
                summary_text="",
                status="running",
            ),
        )
        connection.commit()

        for candidate in candidates:
            try:
                filter_result = apply_keyword_filter(candidate)
                if not filter_result.passed:
                    continue

                matched_count += 1
                candidate.matched_keywords = filter_result.matched_keywords

                repo_slug = candidate.repo_name.split("/", 1)[1]
                raw_readme = fetch_readme(
                    session=session,
                    owner=candidate.owner,
                    repo=repo_slug,
                    timeout=settings.request_timeout,
                )
                cleaned_readme = clean_readme(raw_readme, settings.max_readme_chars)
                candidate.readme_excerpt = build_readme_excerpt(cleaned_readme, settings.max_readme_excerpt_chars)

                analysis = analyze_repository(
                    repo=candidate,
                    readme_excerpt=candidate.readme_excerpt,
                    settings=settings,
                    use_llm=use_llm,
                )
                final_score = score_repository(candidate, analysis)

                ranked_repo = RankedRepo(
                    repo_name=candidate.repo_name,
                    owner=candidate.owner,
                    url=candidate.url,
                    description=candidate.description,
                    language=candidate.language,
                    stars_total=candidate.stars_total,
                    stars_period=candidate.stars_period,
                    since=candidate.since,
                    fetched_at=candidate.fetched_at,
                    snapshot_date=candidate.snapshot_date,
                    matched_keywords=candidate.matched_keywords,
                    readme_excerpt=candidate.readme_excerpt,
                    summary=analysis.summary,
                    why_it_matters=analysis.why_it_matters,
                    project_type=analysis.project_type,
                    opportunity_type=analysis.opportunity_type,
                    action_suggestion=analysis.action_suggestion,
                    personal_relevance=analysis.personal_relevance,
                    opportunity_score=final_score,
                    reason=analysis.reason,
                    raw_llm_response=analysis.raw_llm_response,
                    normalized_llm_json=analysis.normalized_llm_json,
                )
                analyzed_repositories.append(ranked_repo)
                insert_repo_snapshot(connection, ranked_repo, report_run_id=report_run_id)
                connection.commit()
                logger.info("Analyzed %s with score %.1f", ranked_repo.repo_name, ranked_repo.opportunity_score)
            except Exception as exc:
                logger.exception("Failed to process %s: %s", candidate.repo_name, exc)

        today_snapshots = get_snapshots_by_run(connection, report_run_id)
        recent_snapshots = list_recent_snapshots(connection, days=7, since=since)
        daily_judgment = build_daily_judgment(today_snapshots, recent_snapshots)

        top_keywords = get_top_keywords_for_day(today_snapshots)
        top_project_types = get_top_project_types_for_day(today_snapshots)
        best_repos = get_best_repos_for_day(today_snapshots, limit=top_n)
        recent_theme_distribution = get_recent_theme_distribution(recent_snapshots)

        logger.info("Top keywords today: %s", top_keywords)
        logger.info("Top project types today: %s", top_project_types)
        logger.info("Recent theme distribution: %s", recent_theme_distribution)

        repo_lookup = {repo.repo_name: repo for repo in analyzed_repositories}
        ranked_top = [repo_lookup[snapshot.repo_name] for snapshot in best_repos if snapshot.repo_name in repo_lookup]
        if not ranked_top:
            ranked_top = rank_repositories(analyzed_repositories, top_n)

        messages, top_theme, summary_text = build_report_messages(ranked_top, since, daily_judgment=daily_judgment)

        status = "dry_run"
        message_ids: list[int] = []

        if dry_run:
            _print_dry_run(messages)
        else:
            if not settings.telegram_bot_token or not settings.telegram_chat_id:
                logger.error("Telegram config missing. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID or use --dry-run.")
                status = "send_skipped_missing_config"
            else:
                try:
                    message_ids = send_telegram_messages(
                        bot_token=settings.telegram_bot_token,
                        chat_id=settings.telegram_chat_id,
                        messages=messages,
                        timeout=settings.request_timeout,
                    )
                    status = "sent"
                except Exception as exc:
                    logger.exception("Failed to send Telegram report: %s", exc)
                    status = "send_failed"

        update_report_run_status(
            connection=connection,
            report_run_id=report_run_id,
            status=status,
            summary_text=summary_text,
            top_theme=top_theme,
            candidate_count=len(candidates),
            matched_count=matched_count,
            analyzed_count=len(analyzed_repositories),
            selected_count=len(ranked_top),
            telegram_message_ids=message_ids,
        )
        connection.commit()

    logger.info(
        "Run completed | candidates=%s matched=%s analyzed=%s selected=%s",
        len(candidates),
        matched_count,
        len(analyzed_repositories),
        min(len(analyzed_repositories), top_n),
    )
    return 0


def _print_dry_run(messages: list[str]) -> None:
    for index, message in enumerate(messages, start=1):
        header = f"\n--- Report Chunk {index}/{len(messages)} ---\n"
        sys.stdout.buffer.write(header.encode("utf-8", errors="replace"))
        sys.stdout.buffer.write((message + "\n").encode("utf-8", errors="replace"))
