from __future__ import annotations

from models.report import DailyJudgment
from models.repo import RankedRepo
from utils.text import html_escape, truncate_text

OPPORTUNITY_TYPE_ALIASES = {
    "cloneable": "可做类似",
    "extensible": "可做衍生",
    "contributable": "可贡献涨粉",
    "content-worthy": "可写内容",
    "monitor": "值得持续跟踪",
}

MAX_MESSAGE_LENGTH = 3800


def build_report_messages(
    repositories: list[RankedRepo],
    since: str,
    daily_judgment: DailyJudgment | None = None,
) -> tuple[list[str], str, str]:
    if not repositories:
        empty = (
            "<b>GitHub Opportunity Radar</b>\n"
            f"周期：<b>{html_escape(since)}</b>\n\n"
            "今天没有筛出足够相关的 repo。"
        )
        return [empty], "暂无明显热点", "今天没有筛出足够相关的仓库。"

    top_theme = daily_judgment.top_theme if daily_judgment else _get_top_theme(repositories)
    summary_text = daily_judgment.daily_judgment if daily_judgment else _build_fallback_summary(repositories, top_theme)

    header = (
        "<b>GitHub Opportunity Radar</b>\n"
        f"周期：<b>{html_escape(since)}</b>\n"
        f"{_build_header_insights(daily_judgment, top_theme, summary_text)}"
        f"候选结果：{len(repositories)} 个\n"
    )

    blocks = [header]
    for index, repo in enumerate(repositories, start=1):
        aliases = _translate_opportunity_types(repo.opportunity_type)
        block = (
            f"\n<b>{index}. {html_escape(repo.repo_name)}</b>\n"
            f"语言：{html_escape(repo.language)} | 总 Stars：{repo.stars_total} | 本周期：{repo.stars_period}\n"
            f"类型：{html_escape(repo.project_type)} | 机会：{html_escape(aliases)} | 评分：<b>{repo.opportunity_score:.1f}</b>\n"
            f"总结：{html_escape(truncate_text(repo.summary, 140))}\n"
            f"原因：{html_escape(truncate_text(repo.why_it_matters, 160))}\n"
            f"动作：{html_escape(truncate_text(repo.action_suggestion, 110))}\n"
            f"<a href=\"{html_escape(repo.url)}\">GitHub 链接</a>\n"
        )
        blocks.append(block)

    return _chunk_messages(blocks), top_theme, summary_text


def _chunk_messages(blocks: list[str]) -> list[str]:
    messages: list[str] = []
    current = ""
    for block in blocks:
        if len(current) + len(block) <= MAX_MESSAGE_LENGTH:
            current += block
            continue
        if current:
            messages.append(current.strip())
        current = block
    if current:
        messages.append(current.strip())
    return messages


def _get_top_theme(repositories: list[RankedRepo]) -> str:
    counter: dict[str, int] = {}
    for repo in repositories:
        for keyword in repo.matched_keywords[:3]:
            counter[keyword] = counter.get(keyword, 0) + 1
    if not counter:
        return "广义 builder 工具"
    top_items = [item for item, _ in sorted(counter.items(), key=lambda item: (-item[1], item[0]))[:2]]
    return " / ".join(top_items)


def _translate_opportunity_types(raw_value: list[str]) -> str:
    aliases = [OPPORTUNITY_TYPE_ALIASES.get(item, item) for item in raw_value]
    return " / ".join(aliases) if aliases else OPPORTUNITY_TYPE_ALIASES["monitor"]


def _build_fallback_summary(repositories: list[RankedRepo], top_theme: str) -> str:
    fork_signal = "有明显适合 fork-and-ship 的项目" if any("cloneable" in repo.opportunity_type for repo in repositories) else "今天更适合观察和记录"
    return f"今日最值得关注赛道：{top_theme}；{fork_signal}。"


def _build_header_insights(
    daily_judgment: DailyJudgment | None,
    top_theme: str,
    summary_text: str,
) -> str:
    if daily_judgment is None:
        return f"趋势判断：{html_escape(summary_text)}\n"

    best_clone = daily_judgment.best_clone_candidate.repo_name if daily_judgment.best_clone_candidate else "暂无"
    best_extension = daily_judgment.best_extension_candidate.repo_name if daily_judgment.best_extension_candidate else "暂无"
    best_contribution = daily_judgment.best_contribution_candidate.repo_name if daily_judgment.best_contribution_candidate else "暂无"
    best_content = daily_judgment.best_content_candidate.repo_name if daily_judgment.best_content_candidate else "暂无"
    best_watch = daily_judgment.best_long_term_watch.repo_name if daily_judgment.best_long_term_watch else "暂无"

    return (
        f"Top Theme：<b>{html_escape(top_theme)}</b> ({html_escape(daily_judgment.theme_trend)})\n"
        f"Clone Candidate：{html_escape(best_clone)}\n"
        f"Why：{html_escape(daily_judgment.clone_candidate_why_selected or '暂无')}\n"
        f"Extension Candidate：{html_escape(best_extension)}\n"
        f"Why：{html_escape(daily_judgment.extension_candidate_why_selected or '暂无')}\n"
        f"Contribution Candidate：{html_escape(best_contribution)}\n"
        f"Why：{html_escape(daily_judgment.contribution_candidate_why_selected or '暂无')}\n"
        f"Content Candidate：{html_escape(best_content)}\n"
        f"Why：{html_escape(daily_judgment.content_candidate_why_selected or '暂无')}\n"
        f"Long-term Watch：{html_escape(best_watch)}\n"
        f"Why：{html_escape(daily_judgment.long_term_watch_why_selected or '暂无')}\n"
        f"Judgment：{html_escape(summary_text)}\n"
    )
