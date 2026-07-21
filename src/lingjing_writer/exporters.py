"""Export completed story projects to portable Markdown and JSON files."""

from __future__ import annotations

import re

from .models import AppState, CharacterProfile, PlotBeat


ENDING_LABELS = {
    "hopeful": "希望 / 圆满结局",
    "bittersweet": "苦涩但有希望",
    "tragic": "悲剧结局",
    "open": "开放式结局",
}


def export_project_json(state: AppState) -> str:
    """Return the complete validated project state as readable UTF-8 JSON."""
    _require_complete_project(state)
    return state.model_dump_json(indent=2)


def export_project_markdown(state: AppState) -> str:
    """Build a self-contained story planning document for human readers."""
    setup, outline, overview, report = _require_complete_project(state)
    lines = [
        f"# {setup.title}",
        "",
        f"> {overview.logline}",
        "",
        "## 项目方向",
        "",
        f"- 题材类型：{state.brief.genre}",
        f"- 核心主题：{state.brief.theme}",
        f"- 整体氛围：{state.brief.tone}",
        f"- 原始创意：{state.brief.idea}",
        f"- 结局方向：{state.brief.ending_preference}",
        "",
        "## 故事设定",
        "",
        f"**一句话前提：** {setup.premise}",
        "",
        f"**世界观：** {setup.world_setting}",
        "",
        f"**世界规则：** {setup.world_rules}",
        "",
        f"**核心冲突：** {setup.central_conflict}",
        "",
        f"**成败代价：** {setup.stakes}",
        "",
        "## 角色设定",
        "",
        "### 主角",
        "",
        *_character_markdown(setup.protagonist),
        "",
        "### 主要 NPC",
        "",
    ]
    for index, npc in enumerate(setup.npcs, start=1):
        lines.extend([f"#### NPC {index}：{npc.name}", "", *_character_markdown(npc), ""])

    lines.extend(["## 完整剧情脉络", "", f"**总梗概：** {outline.synopsis}", ""])
    lines.extend(_beat_markdown("开头", outline.opening))
    for index, beat in enumerate(outline.major_events, start=1):
        lines.extend(_beat_markdown(f"主要事件 {index}", beat))

    ending = outline.ending
    lines.extend(
        [
            f"### 结局：{ending.title}",
            "",
            f"- 结局类型：{ENDING_LABELS[ending.ending_type]}",
            f"- 触发行动：{ending.trigger}",
            f"- 最终结果：{ending.outcome}",
            f"- 主角落点：{ending.protagonist_resolution}",
            f"- 世界落点：{ending.world_resolution}",
            "",
            "## 人物与伏笔总览",
            "",
            f"**主角弧光：** {overview.protagonist_arc}",
            "",
            "### NPC 剧情功能",
            "",
            *[f"- {item}" for item in overview.npc_functions],
            "",
            "### 伏笔追踪",
            "",
        ]
    )
    if not overview.clue_payoff:
        lines.append("- 当前没有登记伏笔。")
    for index, clue in enumerate(overview.clue_payoff, start=1):
        status = "已回收" if clue.status == "resolved" else "待回收"
        lines.extend(
            [
                f"#### 伏笔 {index}：{clue.content}",
                "",
                f"- 状态：{status}",
                f"- 埋设位置：{'、'.join(clue.planted_at) or '未记录'}",
                f"- 回收位置：{'、'.join(clue.resolved_at) or '尚未回收'}",
                "",
            ]
        )

    lines.extend(
        [
            "## 一致性检查",
            "",
            f"- 结构评分：{report.score}/100",
            f"- 检查状态：{report.overall_status}",
            f"- 总结：{report.summary}",
            "",
        ]
    )
    for issue in report.issues:
        suggestion = f"；建议：{issue.suggestion}" if issue.suggestion else ""
        lines.append(f"- [{issue.severity}] {issue.category}：{issue.message}{suggestion}")

    lines.extend(["", "---", "由灵境编剧台生成并经用户编辑确认。", ""])
    return "\n".join(lines)


def safe_export_filename(title: str) -> str:
    """Create a Windows-safe base filename while retaining Chinese characters."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", title).strip(" ._")
    return cleaned[:60] or "灵境编剧项目"


def _require_complete_project(state: AppState):
    """Return complete project parts or reject premature exports."""
    parts = (state.story_setup, state.story_outline, state.overview, state.consistency_report)
    if state.brief is None or any(part is None for part in parts):
        raise ValueError("项目尚未完成，无法导出。")
    return parts


def _character_markdown(character: CharacterProfile) -> list[str]:
    """Format one character profile as compact Markdown bullets."""
    return [
        f"- 姓名：{character.name}",
        f"- 年龄：{character.age}",
        f"- 角色类型：{character.archetype}",
        f"- 剧情功能：{character.role}",
        f"- 性格：{character.personality}",
        f"- 表层目标：{character.desire}",
        f"- 深层动机：{character.motivation}",
        f"- 缺陷：{character.flaw}",
        f"- 与主角关系：{character.relationship}",
        f"- 秘密：{character.secret or '无'}",
    ]


def _beat_markdown(label: str, beat: PlotBeat) -> list[str]:
    """Format one causal plot beat and its clue changes."""
    return [
        f"### {label}：{beat.title}",
        "",
        f"- 发生原因：{beat.cause}",
        f"- 参与角色：{'、'.join(beat.participants)}",
        f"- 具体事件：{beat.event}",
        f"- 直接后果：{beat.consequence}",
        f"- 人物变化：{beat.character_change}",
        f"- 埋下伏笔：{'、'.join(beat.clues_planted) or '无'}",
        f"- 回收伏笔：{'、'.join(beat.clues_resolved) or '无'}",
        "",
    ]
