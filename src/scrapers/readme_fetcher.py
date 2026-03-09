from __future__ import annotations

import base64
import logging

import requests

logger = logging.getLogger(__name__)


def fetch_readme(
    session: requests.Session,
    owner: str,
    repo: str,
    timeout: int = 20,
) -> str:
    url = f"https://api.github.com/repos/{owner}/{repo}/readme"
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    try:
        response = session.get(url, headers=headers, timeout=timeout)
        if response.status_code == 404:
            logger.warning("README not found for %s/%s", owner, repo)
            return ""

        response.raise_for_status()
        payload = response.json()
        content = payload.get("content", "")
        encoding = payload.get("encoding", "")

        if encoding == "base64" and content:
            decoded = base64.b64decode(content).decode("utf-8", errors="ignore")
            return decoded

        return ""
    except requests.RequestException as exc:
        logger.warning("Failed to fetch README for %s/%s: %s", owner, repo, exc)
        return ""
