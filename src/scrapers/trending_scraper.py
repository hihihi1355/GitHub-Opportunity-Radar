from __future__ import annotations

import logging
import re

import requests
from bs4 import BeautifulSoup

from models.repo import RepoCandidate
from utils.time_utils import utc_now_iso, utc_today

logger = logging.getLogger(__name__)


def fetch_trending_repositories(
    session: requests.Session,
    since: str,
    limit: int = 25,
    timeout: int = 20,
) -> list[RepoCandidate]:
    url = f"https://github.com/trending?since={since}"
    logger.info("Fetching GitHub Trending page: %s", url)

    response = session.get(url, timeout=timeout)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")
    fetched_at = utc_now_iso()
    snapshot_date = utc_today()
    repos: list[RepoCandidate] = []

    for article in soup.select("article.Box-row")[:limit]:
        anchor = article.select_one("h2 a")
        if not anchor or not anchor.get("href"):
            continue

        href = anchor["href"].strip()
        owner, repo_name = [part.strip() for part in href.strip("/").split("/", 1)]
        description = _get_text(article.select_one("p"))
        language = _get_text(article.select_one('[itemprop="programmingLanguage"]')) or "Unknown"
        stars_total = _parse_number(_get_text(article.select_one('a[href$="/stargazers"]')))

        period_text = _get_text(article.select_one("span.d-inline-block.float-sm-right"))
        stars_period = _parse_number(period_text)

        repos.append(
            RepoCandidate(
                repo_name=f"{owner}/{repo_name}",
                owner=owner,
                url=f"https://github.com{href}",
                description=description or "No description provided.",
                language=language,
                stars_total=stars_total,
                stars_period=stars_period,
                since=since,
                fetched_at=fetched_at,
                snapshot_date=snapshot_date,
            )
        )

    logger.info("Fetched %s trending repositories for since=%s", len(repos), since)
    return repos


def _parse_number(value: str) -> int:
    digits = re.sub(r"[^\d]", "", value or "")
    return int(digits) if digits else 0


def _get_text(tag: object) -> str:
    if tag is None:
        return ""
    return " ".join(getattr(tag, "stripped_strings", []))
