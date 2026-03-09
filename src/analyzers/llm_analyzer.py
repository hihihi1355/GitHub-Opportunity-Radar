from __future__ import annotations

import json
import logging
from pathlib import Path

import requests

from config import Settings
from models.analysis import OpportunityAnalysis
from models.repo import RepoCandidate
from utils.text import extract_json_object, safe_json_dumps, truncate_text

logger = logging.getLogger(__name__)

DEFAULT_ANALYSIS = {
    "summary": "A trending GitHub repository worth reviewing.",
    "why_it_matters": "It matches the tracked themes and is gaining momentum on GitHub Trending.",
    "project_type": "tool",
    "opportunity_type": ["monitor"],
    "action_suggestion": "Read the README and evaluate whether it can inspire a small derivative project.",
    "personal_relevance": "Moderately relevant to AI, automation, or builder-focused workflows.",
    "opportunity_score": 6.0,
    "reason": "Relevant theme plus early momentum, but needs manual review for execution potential.",
}

PROJECT_TYPE_HINTS: dict[str, str] = {
    "sdk": "framework",
    "framework": "framework",
    "library": "framework",
    "agent": "application",
    "bot": "application",
    "workflow": "tool",
    "automation": "tool",
    "cli": "tool",
    "infra": "infrastructure",
    "node": "infrastructure",
    "chain": "infrastructure",
    "paper": "research",
    "benchmark": "research",
}


def analyze_repository(
    repo: RepoCandidate,
    readme_excerpt: str,
    settings: Settings,
    use_llm: bool,
) -> OpportunityAnalysis:
    if not use_llm or not settings.llm_api_key:
        fallback = build_fallback_analysis(repo, readme_excerpt, reason_prefix="LLM disabled or not configured")
        return _payload_to_analysis(fallback)

    prompt_text = Path(settings.prompt_path).read_text(encoding="utf-8")
    user_prompt = _build_user_prompt(repo, readme_excerpt)
    payload = {
        "model": settings.llm_model,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": prompt_text},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
    }
    url = f"{settings.llm_base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=settings.llm_timeout)
        response.raise_for_status()
        data = response.json()
        raw_response = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )
        parsed = _parse_analysis_json(raw_response)
        return _payload_to_analysis(
            _build_analysis_payload(
                parsed=parsed,
                raw_llm_response=raw_response,
            )
        )
    except (requests.RequestException, ValueError, KeyError, IndexError, json.JSONDecodeError) as exc:
        logger.warning("LLM analysis failed for %s: %s", repo.repo_name, exc)
        fallback = build_fallback_analysis(repo, readme_excerpt, reason_prefix=f"LLM fallback due to error: {exc}")
        return _payload_to_analysis(fallback)


def build_fallback_analysis(
    repo: RepoCandidate,
    readme_excerpt: str,
    reason_prefix: str,
) -> dict[str, object]:
    description = repo.description or "Trending repository"
    project_type = _infer_project_type(repo, readme_excerpt)
    opportunity_type = _infer_opportunity_type(repo, readme_excerpt)

    summary = truncate_text(description, 160)
    why_it_matters = (
        f"This repo is trending on GitHub ({repo.stars_period} stars in the selected period) "
        f"and matches keywords: {', '.join(repo.matched_keywords[:4]) or 'general relevance'}."
    )
    action_suggestion = _infer_action_suggestion(opportunity_type)
    personal_relevance = (
        f"Strong overlap with builder themes around {', '.join(repo.matched_keywords[:3]) or 'automation'}."
    )
    opportunity_score = 6.0 + min(repo.stars_period / 500, 1.5)
    reason = (
        f"{reason_prefix}. The repo appears to be a {project_type} with builder relevance and current momentum."
    )

    payload = dict(DEFAULT_ANALYSIS)
    payload.update(
        {
            "summary": summary,
            "why_it_matters": why_it_matters,
            "project_type": project_type,
            "opportunity_type": opportunity_type,
            "action_suggestion": action_suggestion,
            "personal_relevance": personal_relevance,
            "opportunity_score": round(min(opportunity_score, 8.0), 1),
            "reason": reason,
        }
    )
    return _build_analysis_payload(
        parsed=payload,
        raw_llm_response=reason_prefix,
    )


def _build_user_prompt(repo: RepoCandidate, readme_excerpt: str) -> str:
    return (
        f"repo_name: {repo.repo_name}\n"
        f"url: {repo.url}\n"
        f"description: {repo.description}\n"
        f"language: {repo.language}\n"
        f"stars_total: {repo.stars_total}\n"
        f"stars_period: {repo.stars_period}\n"
        f"since: {repo.since}\n"
        f"matched_keywords: {', '.join(repo.matched_keywords)}\n"
        f"readme_excerpt:\n{readme_excerpt or 'README not available.'}"
    )


def _parse_analysis_json(raw_text: str) -> dict[str, object]:
    json_candidate = extract_json_object(raw_text) or raw_text
    payload = json.loads(json_candidate)
    merged = dict(DEFAULT_ANALYSIS)
    merged.update(payload)
    merged["opportunity_type"] = _normalize_opportunity_types(merged.get("opportunity_type"))
    merged["opportunity_score"] = float(merged.get("opportunity_score", DEFAULT_ANALYSIS["opportunity_score"]))
    merged["summary"] = truncate_text(str(merged["summary"]), 220)
    merged["why_it_matters"] = truncate_text(str(merged["why_it_matters"]), 280)
    merged["action_suggestion"] = truncate_text(str(merged["action_suggestion"]), 220)
    merged["personal_relevance"] = truncate_text(str(merged["personal_relevance"]), 220)
    merged["reason"] = truncate_text(str(merged["reason"]), 280)
    return merged


def _payload_to_analysis(payload: dict[str, object]) -> OpportunityAnalysis:
    return OpportunityAnalysis(
        summary=str(payload["summary"]),
        why_it_matters=str(payload["why_it_matters"]),
        project_type=str(payload["project_type"]),
        opportunity_type=list(payload["opportunity_type"]),
        action_suggestion=str(payload["action_suggestion"]),
        personal_relevance=str(payload["personal_relevance"]),
        opportunity_score=float(payload["opportunity_score"]),
        reason=str(payload["reason"]),
        raw_llm_response=str(payload["raw_llm_response"]),
        normalized_llm_json=str(payload["normalized_llm_json"]),
    )


def _infer_project_type(repo: RepoCandidate, readme_excerpt: str) -> str:
    haystack = " ".join([repo.repo_name.lower(), repo.description.lower(), readme_excerpt.lower()])
    for keyword, project_type in PROJECT_TYPE_HINTS.items():
        if keyword in haystack:
            return project_type
    return "tool"


def _infer_opportunity_type(repo: RepoCandidate, readme_excerpt: str) -> list[str]:
    haystack = " ".join([repo.repo_name.lower(), repo.description.lower(), readme_excerpt.lower()])
    labels: list[str] = []
    if any(word in haystack for word in ("template", "starter", "boilerplate", "clone")):
        labels.append("cloneable")
    if any(word in haystack for word in ("sdk", "api", "plugin", "workflow", "extension")):
        labels.append("extensible")
    if any(word in haystack for word in ("issue", "contribute", "docs", "documentation")):
        labels.append("contributable")
    if any(word in haystack for word in ("agent", "llm", "trading", "web3", "infra")):
        labels.append("content-worthy")
    if not labels:
        labels.append("monitor")
    return labels[:3]


def _infer_action_suggestion(opportunity_type: list[str]) -> str:
    if "cloneable" in opportunity_type:
        return "Assess whether you can ship a narrower clone for a specific niche within one weekend."
    if "extensible" in opportunity_type:
        return "Look for integrations, plugins, or workflow layers you can build on top of this repo."
    if "contributable" in opportunity_type:
        return "Scan open issues and docs gaps for a quick contribution that can improve visibility."
    if "content-worthy" in opportunity_type:
        return "Write a short teardown on what the project does, who it is for, and where the gap is."
    return "Add it to a watchlist and re-check momentum plus differentiation in the next few days."


def _normalize_opportunity_types(value: object) -> list[str]:
    if isinstance(value, list):
        normalized = [str(item).strip() for item in value if str(item).strip()]
    elif isinstance(value, str):
        normalized = [item.strip() for item in value.split(",") if item.strip()]
    else:
        normalized = []

    return normalized or list(DEFAULT_ANALYSIS["opportunity_type"])


def _build_analysis_payload(parsed: dict[str, object], raw_llm_response: str) -> dict[str, object]:
    payload = dict(parsed)
    payload["raw_llm_response"] = raw_llm_response
    payload["normalized_llm_json"] = safe_json_dumps(
        {
            "summary": payload["summary"],
            "why_it_matters": payload["why_it_matters"],
            "project_type": payload["project_type"],
            "opportunity_type": payload["opportunity_type"],
            "action_suggestion": payload["action_suggestion"],
            "personal_relevance": payload["personal_relevance"],
            "opportunity_score": payload["opportunity_score"],
            "reason": payload["reason"],
        }
    )
    return payload
