from __future__ import annotations

from collections import Counter, defaultdict

from analyzers.history_aggregator import get_top_keywords_for_day
from models.report import DailyJudgment
from models.repo import SnapshotRecord


def build_daily_judgment(
    today_snapshots: list[SnapshotRecord],
    recent_snapshots: list[SnapshotRecord],
) -> DailyJudgment:
    if not today_snapshots:
        return DailyJudgment(
            daily_judgment="今天没有足够数据生成判断。",
            top_theme="暂无明显主题",
            theme_trend="stable",
            best_clone_candidate=None,
            clone_candidate_why_selected="",
            best_extension_candidate=None,
            extension_candidate_why_selected="",
            best_contribution_candidate=None,
            contribution_candidate_why_selected="",
            best_content_candidate=None,
            content_candidate_why_selected="",
            best_long_term_watch=None,
            long_term_watch_why_selected="",
        )

    top_theme, theme_trend = _pick_top_theme(today_snapshots, recent_snapshots)
    trend_map = _calculate_theme_trends(recent_snapshots)
    recent_counts = _calculate_repo_repeat_counts(recent_snapshots)
    assigned_repo_names: set[str] = set()

    best_clone_candidate = _pick_best_clone_candidate(today_snapshots, assigned_repo_names)
    _assign_candidate(best_clone_candidate, assigned_repo_names)
    clone_candidate_why_selected = _build_clone_why(best_clone_candidate)

    best_extension_candidate = _pick_best_extension_candidate(today_snapshots, assigned_repo_names)
    _assign_candidate(best_extension_candidate, assigned_repo_names)
    extension_candidate_why_selected = _build_extension_why(best_extension_candidate)

    best_contribution_candidate = _pick_best_contribution_candidate(today_snapshots, assigned_repo_names)
    _assign_candidate(best_contribution_candidate, assigned_repo_names)
    contribution_candidate_why_selected = _build_contribution_why(best_contribution_candidate)

    best_content_candidate = _pick_best_content_candidate(
        today_snapshots,
        assigned_repo_names,
        top_theme=top_theme,
        trend_map=trend_map,
    )
    _assign_candidate(best_content_candidate, assigned_repo_names)
    content_candidate_why_selected = _build_content_why(best_content_candidate, top_theme, theme_trend)

    best_long_term_watch = _pick_best_long_term_watch(
        today_snapshots,
        recent_counts,
        excluded_repo_names=assigned_repo_names,
    )
    long_term_watch_why_selected = _build_long_term_watch_why(best_long_term_watch, recent_counts)

    lines = [f"今日最值得关注赛道：{top_theme}（{_translate_trend(theme_trend)}）。"]
    if best_clone_candidate:
        lines.append(f"最适合做类似：{best_clone_candidate.repo_name}。")
    if best_extension_candidate:
        lines.append(f"最适合做衍生：{best_extension_candidate.repo_name}。")
    if best_contribution_candidate:
        lines.append(f"最适合贡献涨粉：{best_contribution_candidate.repo_name}。")
    if best_content_candidate:
        lines.append(f"最适合写内容：{best_content_candidate.repo_name}。")
    if best_long_term_watch:
        lines.append(f"最值得持续跟踪：{best_long_term_watch.repo_name}。")

    return DailyJudgment(
        daily_judgment=" ".join(lines),
        top_theme=top_theme,
        theme_trend=theme_trend,
        best_clone_candidate=best_clone_candidate,
        clone_candidate_why_selected=clone_candidate_why_selected,
        best_extension_candidate=best_extension_candidate,
        extension_candidate_why_selected=extension_candidate_why_selected,
        best_contribution_candidate=best_contribution_candidate,
        contribution_candidate_why_selected=contribution_candidate_why_selected,
        best_content_candidate=best_content_candidate,
        content_candidate_why_selected=content_candidate_why_selected,
        best_long_term_watch=best_long_term_watch,
        long_term_watch_why_selected=long_term_watch_why_selected,
    )


def _pick_top_theme(today_snapshots: list[SnapshotRecord], recent_snapshots: list[SnapshotRecord]) -> tuple[str, str]:
    today_counts = dict(get_top_keywords_for_day(today_snapshots, limit=10))
    if not today_counts:
        return "广义 builder 工具", "stable"

    trend_map = _calculate_theme_trends(recent_snapshots)
    trend_bonus = {"rising": 1.5, "stable": 0.5, "cooling": -0.5}

    ranked = sorted(
        today_counts.items(),
        key=lambda item: (
            item[1] + trend_bonus.get(trend_map.get(item[0], "stable"), 0.0),
            item[1],
            item[0],
        ),
        reverse=True,
    )
    top_theme = ranked[0][0]
    return top_theme, trend_map.get(top_theme, "stable")


def _pick_best_clone_candidate(
    today_snapshots: list[SnapshotRecord],
    excluded_repo_names: set[str],
) -> SnapshotRecord | None:
    candidates = [
        snapshot
        for snapshot in today_snapshots
        if snapshot.repo_name not in excluded_repo_names
        and "cloneable" in snapshot.opportunity_type
        and snapshot.project_type in {"tool", "application", "framework"}
    ]
    return _pick_best(
        candidates,
        scorer=lambda item: (
            _contains_any(item, ("template", "starter", "boilerplate", "demo", "workflow", "agent")),
            item.opportunity_score,
            item.stars_period,
            item.stars_total,
        ),
    )


def _pick_best_extension_candidate(
    today_snapshots: list[SnapshotRecord],
    excluded_repo_names: set[str],
) -> SnapshotRecord | None:
    candidates = [
        snapshot
        for snapshot in today_snapshots
        if snapshot.repo_name not in excluded_repo_names
        and "extensible" in snapshot.opportunity_type
        and snapshot.project_type in {"framework", "infrastructure", "tool"}
    ]
    return _pick_best(
        candidates,
        scorer=lambda item: (
            _contains_any(item, ("plugin", "sdk", "api", "integration", "extension", "workflow")),
            item.opportunity_score,
            item.stars_period,
            item.stars_total,
        ),
    )


def _pick_best_contribution_candidate(
    today_snapshots: list[SnapshotRecord],
    excluded_repo_names: set[str],
) -> SnapshotRecord | None:
    candidates = [
        snapshot
        for snapshot in today_snapshots
        if snapshot.repo_name not in excluded_repo_names
        and "contributable" in snapshot.opportunity_type
    ]
    return _pick_best(
        candidates,
        scorer=lambda item: (
            _contains_any(item, ("doc", "documentation", "issue", "example", "integration", "plugin", "sdk")),
            item.opportunity_score,
            item.stars_period,
            item.stars_total,
        ),
    )


def _pick_best_content_candidate(
    today_snapshots: list[SnapshotRecord],
    excluded_repo_names: set[str],
    top_theme: str,
    trend_map: dict[str, str],
) -> SnapshotRecord | None:
    candidates = [
        snapshot
        for snapshot in today_snapshots
        if snapshot.repo_name not in excluded_repo_names
        and "content-worthy" in snapshot.opportunity_type
        and snapshot.stars_period >= 30
        and len(snapshot.why_it_matters.strip()) >= 20
    ]
    return _pick_best(
        candidates,
        scorer=lambda item: (
            1 if top_theme in item.matched_keywords else 0,
            1 if any(trend_map.get(keyword) == "rising" for keyword in item.matched_keywords[:3]) else 0,
            _contains_any(item, ("agent", "ai", "web3", "trading", "infra", "llm")),
            item.opportunity_score,
            item.stars_period,
        ),
    )


def _pick_best_long_term_watch(
    today_snapshots: list[SnapshotRecord],
    recent_counts: dict[str, int],
    excluded_repo_names: set[str],
) -> SnapshotRecord | None:
    candidates = [
        snapshot
        for snapshot in today_snapshots
        if snapshot.repo_name not in excluded_repo_names
    ]
    if not candidates:
        return None

    scored = sorted(
        candidates,
        key=lambda item: (
            recent_counts[item.repo_name],
            1 if item.project_type in {"infrastructure", "research"} else 0,
            1 if "monitor" in item.opportunity_type else 0,
            item.opportunity_score,
            item.stars_period,
        ),
        reverse=True,
    )
    return scored[0]


def _pick_best(
    candidates: list[SnapshotRecord],
    scorer,
) -> SnapshotRecord | None:
    if not candidates:
        return None
    return sorted(candidates, key=scorer, reverse=True)[0]


def _build_clone_why(candidate: SnapshotRecord | None) -> str:
    if candidate is None:
        return ""
    signals = _collect_signals(candidate, ("template", "starter", "boilerplate", "demo", "workflow", "agent"))
    if signals:
        return f"命中 cloneable，且有{signals[0]}信号，适合快速做同类变体。"
    if candidate.project_type in {"tool", "application", "framework"}:
        return "命中 cloneable，且项目形态清晰，适合快速做垂直模仿。"
    return "更像可直接模仿的项目，适合先做一版同类产品验证。"


def _build_extension_why(candidate: SnapshotRecord | None) -> str:
    if candidate is None:
        return ""
    signals = _collect_signals(candidate, ("plugin", "sdk", "api", "integration", "extension", "workflow"))
    if signals:
        return f"有{signals[0]}信号，更适合在其上补一层衍生能力。"
    return "更像底座型项目，适合做扩展层而不是直接照抄。"


def _build_contribution_why(candidate: SnapshotRecord | None) -> str:
    if candidate is None:
        return ""
    signals = _collect_signals(candidate, ("docs", "documentation", "issue", "example", "integration", "plugin", "sdk"))
    if signals:
        return f"有{signals[0]}补强空间，适合通过贡献获取曝光。"
    return "贡献切入点较清晰，适合从文档、示例或集成层入手。"


def _build_content_why(candidate: SnapshotRecord | None, top_theme: str, theme_trend: str) -> str:
    if candidate is None:
        return ""
    if top_theme in candidate.matched_keywords and theme_trend == "rising":
        return "贴近今日主赛道且趋势升温，适合写分析或拆解内容。"
    if top_theme in candidate.matched_keywords:
        return "贴近今日主赛道，表达空间明确，适合做内容输出。"
    return "主题表达空间较大，更适合写分析或案例拆解。"


def _build_long_term_watch_why(candidate: SnapshotRecord | None, recent_counts: dict[str, int]) -> str:
    if candidate is None:
        return ""
    if recent_counts.get(candidate.repo_name, 0) >= 2 and candidate.project_type in {"infrastructure", "research"}:
        return "最近多次出现，偏基础设施方向，更适合持续跟踪。"
    if recent_counts.get(candidate.repo_name, 0) >= 2:
        return "最近多次出现，短期不必立刻下手，但值得持续观察。"
    if "monitor" in candidate.opportunity_type:
        return "带有 monitor 信号，更适合先观察再决定是否投入。"
    return "更适合作为中长期观察对象，而不是立刻动手。"


def _calculate_theme_trends(recent_snapshots: list[SnapshotRecord]) -> dict[str, str]:
    unique_dates = sorted({snapshot.snapshot_date for snapshot in recent_snapshots if snapshot.snapshot_date}, reverse=True)
    recent_dates = set(unique_dates[:3])
    prior_dates = set(unique_dates[3:6])

    recent_counts: Counter[str] = Counter()
    prior_counts: Counter[str] = Counter()

    for snapshot in recent_snapshots:
        keywords = snapshot.matched_keywords[:3]
        if snapshot.snapshot_date in recent_dates:
            recent_counts.update(keywords)
        elif snapshot.snapshot_date in prior_dates:
            prior_counts.update(keywords)

    keywords = set(recent_counts) | set(prior_counts)
    trend_map: dict[str, str] = {}
    for keyword in keywords:
        recent_value = recent_counts.get(keyword, 0)
        prior_value = prior_counts.get(keyword, 0)
        trend_map[keyword] = _classify_trend(recent_value, prior_value)
    return trend_map


def _calculate_repo_repeat_counts(recent_snapshots: list[SnapshotRecord]) -> dict[str, int]:
    counts: defaultdict[str, int] = defaultdict(int)
    for snapshot in recent_snapshots:
        counts[snapshot.repo_name] += 1
    return dict(counts)


def _classify_trend(recent_value: int, prior_value: int) -> str:
    if recent_value == 0 and prior_value == 0:
        return "stable"
    if prior_value == 0 and recent_value > 0:
        return "rising"
    if recent_value >= prior_value + 2 or recent_value >= prior_value * 1.5:
        return "rising"
    if recent_value <= max(prior_value - 2, int(prior_value * 0.6)):
        return "cooling"
    return "stable"


def _translate_trend(trend: str) -> str:
    mapping = {
        "rising": "升温",
        "stable": "稳定",
        "cooling": "降温",
    }
    return mapping.get(trend, trend)


def _contains_any(snapshot: SnapshotRecord, terms: tuple[str, ...]) -> int:
    haystack = " ".join(
        [
            snapshot.repo_name.lower(),
            snapshot.description.lower(),
            snapshot.summary.lower(),
            snapshot.why_it_matters.lower(),
            snapshot.readme_excerpt.lower(),
        ]
    )
    return 1 if any(term in haystack for term in terms) else 0


def _collect_signals(snapshot: SnapshotRecord, terms: tuple[str, ...]) -> list[str]:
    haystack = " ".join(
        [
            snapshot.repo_name.lower(),
            snapshot.description.lower(),
            snapshot.summary.lower(),
            snapshot.why_it_matters.lower(),
            snapshot.readme_excerpt.lower(),
        ]
    )
    labels = {
        "template": "template",
        "starter": "starter",
        "boilerplate": "boilerplate",
        "demo": "demo",
        "workflow": "workflow",
        "agent": "agent",
        "plugin": "plugin",
        "sdk": "sdk",
        "api": "API",
        "integration": "integration",
        "extension": "extension",
        "docs": "文档",
        "documentation": "文档",
        "issue": "issue",
        "example": "示例",
    }
    matched: list[str] = []
    for term in terms:
        if term in haystack:
            matched.append(labels.get(term, term))
    return matched


def _assign_candidate(candidate: SnapshotRecord | None, assigned_repo_names: set[str]) -> None:
    if candidate is not None:
        assigned_repo_names.add(candidate.repo_name)
