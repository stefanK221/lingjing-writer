"""Streamlit entry point for the Lingjing Writer planning prototype."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import streamlit as st
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from lingjing_writer.generation_service import (  # noqa: E402
    generate_story_outline,
    generate_story_setup,
    regenerate_story_outline,
    run_consistency_check,
)
from lingjing_writer.exporters import (  # noqa: E402
    export_project_json,
    export_project_markdown,
    safe_export_filename,
)
from lingjing_writer.mock_engine import (  # noqa: E402
    build_story_overview,
    run_consistency_check as run_structural_consistency_check,
)
from lingjing_writer.ollama_engine import LocalAIError  # noqa: E402
from lingjing_writer.models import (  # noqa: E402
    AppState,
    CharacterProfile,
    PlotBeat,
    ProjectBrief,
    StoryEnding,

    StoryOutline,
    StorySetup,
)


PHASE_LABELS = {
    "brief": "创意方向",
    "setup": "故事设定",
    "outline": "剧情脉络",
    "overview": "总览检查",
}


def _apply_styles() -> None:
    """Apply a restrained editorial visual language to the Streamlit shell."""
    st.markdown(
        """
        <style>
        :root {
            --paper: #f5f0e6;
            --ink: #202723;
            --muted: #667068;
            --accent: #a33a2b;
            --line: #d9d0c1;
        }
        .stApp {
            background:
                radial-gradient(circle at 84% 4%, rgba(163, 58, 43, .08), transparent 24rem),
                linear-gradient(180deg, #faf7f0 0%, var(--paper) 100%);
            color: var(--ink);
            font-family: "Source Han Sans SC", "Microsoft YaHei UI", sans-serif;
        }
        h1, h2, h3, h4 {
            font-family: "Source Han Serif SC", "Noto Serif CJK SC", "STSong", serif;
            letter-spacing: .02em;
        }
        h1 { color: #17201b; }
        [data-testid="stForm"] {
            background: rgba(255, 253, 248, .82);
            border: 1px solid var(--line);
            border-radius: 18px;
            padding: 1.35rem 1.45rem 1.5rem;
            box-shadow: 0 18px 45px rgba(55, 47, 36, .06);
        }
        [data-testid="stSidebar"] {
            background: #202923;
        }
        [data-testid="stSidebar"] * { color: #eef0e8; }
        [data-testid="stSidebar"] hr { border-color: #475149; }
        [data-testid="stSidebar"] button {
            background: #2a342d;
            border-color: #536057;
        }
        .stButton > button[kind="primary"],
        [data-testid="stFormSubmitButton"] button[kind="primary"] {
            background: var(--accent);
            border: 0;
            min-height: 3rem;
            font-weight: 700;
        }
        .stButton > button[kind="primary"]:hover,
        [data-testid="stFormSubmitButton"] button[kind="primary"]:hover {
            background: #7f2d22;
        }
        div[data-baseweb="input"], div[data-baseweb="select"] > div,
        textarea {
            border-radius: 10px !important;
        }
        @media (max-width: 720px) {
            .stApp { overflow-x: hidden; }
            .block-container {
                width: 100% !important;
                max-width: 100% !important;
                padding-left: 1rem !important;
                padding-right: 1rem !important;
            }
            [data-testid="stHorizontalBlock"] {
                flex-direction: column !important;
                gap: .5rem !important;
            }
            [data-testid="column"] {
                width: 100% !important;
                flex: 1 1 100% !important;
                min-width: 0 !important;
            }
            [data-testid="stForm"] { padding: 1rem; border-radius: 12px; }
            h1 { font-size: 2rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    """Render the full application and guard the UI against invalid state."""
    st.set_page_config(page_title="灵境编剧台", page_icon="📖", layout="wide")
    _apply_styles()
    st.title("灵境编剧台")
    st.caption("把一个创意，整理成可以继续开发的完整故事脉络")

    state = _load_state()
    _render_sidebar(state)

    try:
        if state.phase == "brief":
            _render_brief(state)
        elif state.phase == "setup":
            _render_setup(state)
        elif state.phase == "outline":
            _render_outline(state)
        elif state.phase == "overview":
            _render_overview(state)
        else:  # pragma: no cover - protected by Pydantic Literal validation
            raise ValueError("未知页面状态。")
    except ValidationError as error:
        st.error("输入内容未通过数据校验，请检查空白字段、年龄和事件数量。")
        with st.expander("查看校验详情"):
            st.code(str(error))
    except ValueError as error:
        st.error(f"流程错误：{error}")
    except LocalAIError as error:
        st.error(str(error))
        st.info("可以重试，或返回第一步选择 Mock 示例模式检查页面流程。")
    except Exception as error:  # pragma: no cover - final UI safety net
        st.error("应用发生未预期错误，请重新开始后再试。")
        with st.expander("查看错误详情"):
            st.code(str(error))


def _load_state() -> AppState:
    """Load and validate state; stale schemas safely return to the first step."""
    raw_state = st.session_state.get("app_state")
    if raw_state is None:
        state = AppState()
        _save_state(state)
        return state
    try:
        return AppState.model_validate(raw_state)
    except ValidationError:
        state = AppState()
        _save_state(state)
        return state


def _save_state(state: AppState) -> None:
    """Persist a validated state snapshot in Streamlit session storage."""
    st.session_state["app_state"] = state.model_dump()


def _render_sidebar(state: AppState) -> None:
    """Show progress and the currently locked creative constraints."""
    phase_order = ["brief", "setup", "outline", "overview"]
    current_index = phase_order.index(state.phase)
    with st.sidebar:
        st.subheader("策划进度")
        for index, phase in enumerate(phase_order):
            marker = "●" if index == current_index else "✓" if index < current_index else "○"
            st.write(f"{marker} {index + 1}. {PHASE_LABELS[phase]}")

        if state.brief is not None:
            st.divider()
            st.caption("当前方向")
            st.write(f"**题材**：{state.brief.genre}")
            st.write(f"**主题**：{state.brief.theme}")
            st.write(f"**主要事件**：{state.brief.event_count} 个")
            st.write(f"**主要 NPC**：{state.brief.npc_count} 名")
            engine_label = "本地 Qwen" if state.generation_mode == "local_ai" else "Mock 示例"
            st.write(f"**生成引擎**：{engine_label}")

        st.divider()
        if st.button("重新开始", use_container_width=True):
            _reset_app()


def _render_brief(state: AppState) -> None:
    """Collect the user's creative direction before generation."""
    st.subheader("先确定故事方向")
    st.write("选择创作边界，再补充你的独特想法。AI 会先生成设定草案，确认后才继续写剧情脉络。")

    previous = state.brief
    with st.form("brief_form"):
        st.markdown("#### 1 · 题材与主题")
        genre_options = ["科幻悬疑", "东方奇幻", "都市怪谈", "历史冒险", "校园青春", "其他题材"]
        theme_options = ["成长与代价", "身份与自我", "选择与责任", "爱与失去", "自由与秩序", "人与自然"]
        genre_col, theme_col = st.columns(2)
        with genre_col:
            genre_choice = st.selectbox(
                "故事题材",
                genre_options,
                index=_matching_index(genre_options, previous.genre if previous else "科幻悬疑"),
            )
            genre_note = st.text_input(
                "题材补充（可选）",
                placeholder="例如：近未来海洋城市、低魔中世纪",
            )
        with theme_col:
            theme_choices = st.multiselect(
                "核心主题方向（可多选）",
                theme_options,
                default=_matching_values(
                    theme_options,
                    previous.theme if previous else "选择与责任",
                    fallback="选择与责任",
                ),
            )
            custom_theme = st.text_input(
                "自定义主题 / 具体讨论的问题",
                value=(
                    _custom_remainder(theme_options, previous.theme)
                    if previous
                    else "人在失去记忆后，是否仍应为过去的选择负责"
                ),
                placeholder="例如：技术能否替人决定什么值得被记住",
            )

        st.markdown("#### 2 · 体验与创意")
        atmosphere_options = ["温暖治愈", "美好浪漫", "艰辛成长", "紧张压迫", "神秘克制", "悲壮史诗"]
        atmosphere_choices = st.multiselect(
            "玩家 / 读者的整体感受（可多选）",
            atmosphere_options,
            default=_matching_values(
                atmosphere_options,
                previous.tone if previous else "神秘克制",
                fallback="神秘克制",
            ),
        )
        custom_atmosphere = st.text_input(
            "自定义感受 / 氛围补充",
            value=(
                _custom_remainder(atmosphere_options, previous.tone)
                if previous
                else "结尾保留一点温度"
            ),
            placeholder="例如：过程艰辛，但不要过度绝望",
        )

        idea = st.text_area(
            "编剧的创意想法",
            value=previous.idea if previous else "",
            placeholder="写下人物、场景、奇观或冲突。例：一名不会做梦的铸钟师，发现古钟里封存着被王朝删除的梦。",
            height=125,
        )

        st.markdown("#### 3 · 结构与结局")
        ending_options = [
            "圆满结局 · 主要目标达成",
            "希望结局 · 付出代价但仍有未来",
            "开放结局 · 保留关键悬念",
            "悲剧结局 · 失败或不可逆牺牲",
            "反转结局 · 最终认知被颠覆",
        ]
        ending_preference = st.selectbox(
            "结局类型",
            ending_options,
            index=_matching_index(ending_options, previous.ending_preference if previous else "希望结局"),
        )
        event_col, npc_col = st.columns(2)
        with event_col:
            event_count = st.radio(
                "中间主要事件",
                options=[2, 3, 4],
                index=[2, 3, 4].index(previous.event_count) if previous else 1,
                horizontal=True,
            )
        with npc_col:
            npc_count = st.slider(
                "主要 NPC 数量",
                min_value=1,
                max_value=5,
                value=previous.npc_count if previous else 3,
            )

        with st.expander("生成设置"):
            generation_label = st.radio(
                "生成方式",
                ["本地 Qwen（真实生成）", "Mock 示例（固定内容）"],
                index=0 if state.generation_mode == "local_ai" else 1,
                horizontal=True,
            )
            st.caption("本地 Qwen 不需要 API Key。首次加载较慢，之后通常更快。")
        submitted = st.form_submit_button("让 AI 生成故事设定", type="primary", use_container_width=True)

    if submitted:
        genre = " · ".join(item for item in [genre_choice, genre_note.strip()] if item)
        selected_themes = [*theme_choices, custom_theme.strip()]
        selected_atmospheres = [*atmosphere_choices, custom_atmosphere.strip()]
        theme = " · ".join(item for item in selected_themes if item)
        tone = " · ".join(item for item in selected_atmospheres if item)
        if not theme:
            raise ValueError("请至少选择或填写一个核心主题方向。")
        if not tone:
            raise ValueError("请至少选择或填写一种整体感受。")
        brief = ProjectBrief(
            genre=genre,
            theme=theme,
            tone=tone,
            idea=idea,
            event_count=event_count,
            npc_count=npc_count,
            ending_preference=ending_preference,
        )
        generation_mode = "local_ai" if generation_label.startswith("本地") else "mock"
        with st.spinner("AI 正在构思故事设定，首次运行会加载模型，请稍候..."):
            setup = generate_story_setup(brief, generation_mode)
        _save_state(
            AppState(
                phase="setup",
                generation_mode=generation_mode,
                brief=brief,
                story_setup=setup,
            )
        )
        st.rerun()


def _matching_index(options: list[str], value: str) -> int:
    """Select the first option represented in a previously saved free-form value."""
    return next((index for index, option in enumerate(options) if option in value), 0)


def _matching_values(
    options: list[str], value: str, fallback: str
) -> list[str]:
    """Restore all built-in options represented in a saved combined value."""
    matches = [option for option in options if option in value]
    return matches or [fallback]


def _custom_remainder(options: list[str], value: str) -> str:
    """Recover the custom portion from a value composed with middot separators."""
    parts = [part.strip() for part in value.split("·")]
    return " · ".join(part for part in parts if part and part not in options)


def _render_setup(state: AppState) -> None:
    """Let the designer edit the generated story bible and characters."""
    if state.brief is None or state.story_setup is None:
        raise ValueError("缺少项目简报或故事设定。")

    setup = state.story_setup
    st.subheader("2. 编辑故事设定与角色")
    st.write("你可以修改任何字段；确认后的版本会成为下一步 AI 生成剧情脉络的固定上下文。")

    with st.form("setup_form"):
        st.markdown("### 故事基础")
        title = st.text_input("暂定标题", value=setup.title)
        premise = st.text_area("一句话前提", value=setup.premise, height=90)
        world_setting = st.text_area("世界观", value=setup.world_setting, height=110)
        world_rules = st.text_area("世界规则", value=setup.world_rules, height=100)
        central_conflict = st.text_area("核心冲突", value=setup.central_conflict, height=90)
        stakes = st.text_area("失败与成功的代价", value=setup.stakes, height=80)
        desired_ending = st.text_input("结局方向", value=setup.desired_ending)

        st.markdown("### 主角")
        protagonist_data = _character_fields(setup.protagonist, "protagonist")

        st.markdown("### NPC")
        npc_data: list[dict[str, Any]] = []
        for index, npc in enumerate(setup.npcs, start=1):
            with st.expander(f"NPC {index}｜{npc.name}", expanded=index == 1):
                npc_data.append(_character_fields(npc, f"npc_{index}"))

        back = st.form_submit_button("返回修改创意方向")
        confirmed = st.form_submit_button("确认设定并生成剧情脉络", type="primary")

    if back:
        _save_state(
            AppState(
                phase="brief", generation_mode=state.generation_mode, brief=state.brief
            )
        )
        st.rerun()
    if confirmed:
        updated_setup = StorySetup(
            title=title,
            premise=premise,
            world_setting=world_setting,
            world_rules=world_rules,
            protagonist=CharacterProfile.model_validate(protagonist_data),
            npcs=[CharacterProfile.model_validate(item) for item in npc_data],
            central_conflict=central_conflict,
            stakes=stakes,
            desired_ending=desired_ending,
        )
        with st.spinner("AI 正在编排开头、主要事件和结局..."):
            outline = generate_story_outline(
                updated_setup, state.brief.event_count, state.generation_mode
            )
        _clear_outline_editor_state(state.brief.event_count)
        _save_state(
            AppState(
                phase="outline",
                generation_mode=state.generation_mode,
                brief=state.brief,
                story_setup=updated_setup,
                story_outline=outline,
            )
        )
        st.rerun()


def _character_fields(character: CharacterProfile, key_prefix: str) -> dict[str, Any]:
    """Render one reusable character editor and return its raw values."""
    col1, col2, col3 = st.columns([2, 1, 2])
    with col1:
        name = st.text_input("姓名", value=character.name, key=f"{key_prefix}_name")
    with col2:
        age = st.number_input(
            "年龄", min_value=0, max_value=200, value=character.age, key=f"{key_prefix}_age"
        )
    with col3:
        archetype = st.text_input(
            "角色类型", value=character.archetype, key=f"{key_prefix}_archetype"
        )
    role = st.text_input("剧情功能", value=character.role, key=f"{key_prefix}_role")
    personality = st.text_input(
        "性格", value=character.personality, key=f"{key_prefix}_personality"
    )
    left, right = st.columns(2)
    with left:
        desire = st.text_area("表层目标", value=character.desire, key=f"{key_prefix}_desire", height=75)
        flaw = st.text_area("缺陷", value=character.flaw, key=f"{key_prefix}_flaw", height=75)
    with right:
        motivation = st.text_area(
            "深层动机", value=character.motivation, key=f"{key_prefix}_motivation", height=75
        )
        relationship = st.text_area(
            "与主角关系", value=character.relationship, key=f"{key_prefix}_relationship", height=75
        )
    secret = st.text_input("秘密（可留空）", value=character.secret, key=f"{key_prefix}_secret")
    return {
        "name": name,
        "age": int(age),
        "role": role,
        "archetype": archetype,
        "personality": personality,
        "desire": desire,
        "motivation": motivation,
        "flaw": flaw,
        "relationship": relationship,
        "secret": secret,
    }


def _render_outline(state: AppState) -> None:
    """Render the editable causal story outline."""
    if state.brief is None or state.story_setup is None or state.story_outline is None:
        raise ValueError("缺少生成剧情脉络所需的数据。")

    outline = state.story_outline
    st.subheader("3. 编辑完整剧情脉络")
    st.write("重点检查每个事件的“原因 → 事件 → 后果”。它们决定整条故事线是否真正连贯。")

    synopsis = st.text_area(
        "故事总梗概", value=outline.synopsis, height=120, key="outline_synopsis"
    )

    with st.expander(f"开头｜{outline.opening.title}", expanded=True):
        opening_data = _beat_fields(outline.opening, "opening")

    event_data: list[dict[str, Any]] = []
    revision_requests: dict[int, str] = {}
    regenerate_flags: dict[int, bool] = {}
    for index, beat in enumerate(outline.major_events, start=1):
        with st.expander(f"主要事件 {index}｜{beat.title}", expanded=True):
            event_data.append(_beat_fields(beat, f"event_{index}"))
            st.divider()
            st.caption(
                "直接修改上方内容，AI 会把当前事件视为新原文，并据此更新后面的剧情。"
            )
            revision_requests[index] = st.text_area(
                "对后续剧情的调整要求（可选）",
                placeholder="例如：让这个决定造成更严重的代价，并在后续加强 NPC 的质疑。",
                height=75,
                key=f"event_{index}_revision",
            )
            rewrite_target = "结局" if index == len(outline.major_events) else "后续剧情"
            regenerate_flags[index] = st.button(
                f"保存事件 {index}，重写{rewrite_target}",
                key=f"regenerate_from_event_{index}",
                use_container_width=True,
            )

    st.markdown("### 结局")
    ending_data = _ending_fields(outline.ending)

    back_col, confirm_col = st.columns([1, 2])
    with back_col:
        back = st.button("返回修改故事设定", use_container_width=True)
    with confirm_col:
        confirmed = st.button(
            "确认脉络并运行总览检查",
            type="primary",
            use_container_width=True,
        )

    regenerated_event = next(
        (index for index, clicked in regenerate_flags.items() if clicked), None
    )

    if back:
        _save_state(
            AppState(
                phase="setup",
                generation_mode=state.generation_mode,
                brief=state.brief,
                story_setup=state.story_setup,
            )
        )
        st.rerun()
    if regenerated_event is not None or confirmed:
        updated_outline = _build_outline_from_editor(
            opening_data, event_data, ending_data, synopsis
        )
    if regenerated_event is not None:
        with st.spinner("AI 正在保留已修改事件，并重写后续剧情..."):
            rewritten_outline = regenerate_story_outline(
                state.story_setup,
                updated_outline,
                regenerated_event,
                revision_requests[regenerated_event].strip(),
                state.generation_mode,
            )
        _clear_outline_editor_state(len(updated_outline.major_events))
        _save_state(
            AppState(
                phase="outline",
                generation_mode=state.generation_mode,
                brief=state.brief,
                story_setup=state.story_setup,
                story_outline=rewritten_outline,
            )
        )
        st.rerun()
    if confirmed:
        overview = build_story_overview(state.story_setup, updated_outline)
        check_mode = "structural"
        check_note = ""
        with st.spinner("正在检查角色、因果、规则与伏笔一致性，请不要关闭页面..."):
            if state.generation_mode == "local_ai":
                try:
                    report = run_consistency_check(
                        state.story_setup, updated_outline, state.generation_mode
                    )
                    check_mode = "ai"
                except LocalAIError as error:
                    # A review failure must not discard an otherwise complete story.
                    report = run_structural_consistency_check(
                        state.story_setup, updated_outline
                    )
                    check_note = f"本地 AI 审稿暂时失败，已自动改用结构规则检查：{error}"
            else:
                report = run_structural_consistency_check(
                    state.story_setup, updated_outline
                )
        _save_state(
            AppState(
                phase="overview",
                generation_mode=state.generation_mode,
                brief=state.brief,
                story_setup=state.story_setup,
                story_outline=updated_outline,
                overview=overview,
                consistency_report=report,
                consistency_check_mode=check_mode,
                consistency_check_note=check_note,
            )
        )
        st.rerun()


def _build_outline_from_editor(
    opening_data: dict[str, Any],
    event_data: list[dict[str, Any]],
    ending_data: dict[str, Any],
    synopsis: str,
) -> StoryOutline:
    """Validate all editable outline fields before saving or regeneration."""
    return StoryOutline(
        opening=PlotBeat.model_validate(opening_data),
        major_events=[PlotBeat.model_validate(item) for item in event_data],
        ending=StoryEnding.model_validate(ending_data),
        synopsis=synopsis,
    )


def _beat_fields(beat: PlotBeat, key_prefix: str) -> dict[str, Any]:
    """Render editable fields for one causal plot beat."""
    title = st.text_input("事件标题", value=beat.title, key=f"{key_prefix}_title")
    cause = st.text_area("发生原因", value=beat.cause, key=f"{key_prefix}_cause", height=80)
    participants = st.text_input(
        "参与角色（用逗号分隔）",
        value="、".join(beat.participants),
        key=f"{key_prefix}_participants",
    )
    event = st.text_area("具体发生什么", value=beat.event, key=f"{key_prefix}_event", height=110)
    consequence = st.text_area(
        "直接后果 / 如何推动下一步",
        value=beat.consequence,
        key=f"{key_prefix}_consequence",
        height=90,
    )
    character_change = st.text_area(
        "人物变化", value=beat.character_change, key=f"{key_prefix}_change", height=80
    )
    left, right = st.columns(2)
    with left:
        planted = st.text_area(
            "埋下伏笔（每行一个）",
            value="\n".join(beat.clues_planted),
            key=f"{key_prefix}_planted",
            height=90,
        )
    with right:
        resolved = st.text_area(
            "回收伏笔（每行一个）",
            value="\n".join(beat.clues_resolved),
            key=f"{key_prefix}_resolved",
            height=90,
        )
    return {
        "order": beat.order,
        "stage": beat.stage,
        "title": title,
        "cause": cause,
        "participants": _split_names(participants),
        "event": event,
        "consequence": consequence,
        "character_change": character_change,
        "clues_planted": _split_lines(planted),
        "clues_resolved": _split_lines(resolved),
    }


def _ending_fields(ending: StoryEnding) -> dict[str, Any]:
    """Render editable ending fields."""
    title = st.text_input("结局标题", value=ending.title, key="ending_title")
    trigger = st.text_area(
        "触发结局的行动", value=ending.trigger, height=80, key="ending_trigger"
    )
    outcome = st.text_area("最终结果", value=ending.outcome, height=110, key="ending_outcome")
    protagonist_resolution = st.text_area(
        "主角落点",
        value=ending.protagonist_resolution,
        height=80,
        key="ending_protagonist_resolution",
    )
    world_resolution = st.text_area(
        "世界落点", value=ending.world_resolution, height=80, key="ending_world_resolution"
    )
    ending_labels = {
        "hopeful": "希望 / 圆满结局",
        "bittersweet": "苦涩但有希望",
        "tragic": "悲剧结局",
        "open": "开放式结局",
    }
    options = list(ending_labels)
    ending_type = st.selectbox(
        "结局类型",
        options,
        index=options.index(ending.ending_type),
        format_func=lambda value: ending_labels[value],
        key="ending_type",
    )
    return {
        "title": title,
        "trigger": trigger,
        "outcome": outcome,
        "protagonist_resolution": protagonist_resolution,
        "world_resolution": world_resolution,
        "ending_type": ending_type,
    }


def _render_overview(state: AppState) -> None:
    """Show the final planning overview and consistency findings."""
    if (
        state.story_setup is None
        or state.story_outline is None
        or state.overview is None
        or state.consistency_report is None
    ):
        raise ValueError("总览数据不完整。")

    st.subheader("4. 剧情总览与检查")
    st.success(f"《{state.story_setup.title}》已形成完整剧情脉络")
    st.info(state.overview.logline)

    timeline_tab, character_tab, clue_tab, check_tab = st.tabs(
        ["时间线", "人物作用", "伏笔", "一致性检查"]
    )
    with timeline_tab:
        for index, item in enumerate(state.overview.timeline):
            st.markdown(f"**{index + 1}. {item}**")
        st.markdown("#### 总梗概")
        st.write(state.story_outline.synopsis)

    with character_tab:
        st.markdown("#### 主角弧光")
        st.write(state.overview.protagonist_arc)
        st.markdown("#### NPC 剧情功能")
        for item in state.overview.npc_functions:
            st.write(f"- {item}")

    with clue_tab:
        if not state.overview.clue_payoff:
            st.info("当前脉络还没有登记伏笔。")
        for index, clue in enumerate(state.overview.clue_payoff, start=1):
            with st.container(border=True):
                status_text = "已回收" if clue.status == "resolved" else "待回收"
                st.markdown(f"#### 伏笔 {index} · {status_text}")
                st.write(f"**主要内容：** {clue.content}")
                start_col, end_col = st.columns(2)
                with start_col:
                    st.caption("开始 / 埋设位置")
                    st.write("、".join(clue.planted_at) or "未记录")
                with end_col:
                    st.caption("结束 / 回收位置")
                    if clue.resolved_at:
                        st.write("、".join(clue.resolved_at))
                    else:
                        st.warning("尚未回收")

    with check_tab:
        report = state.consistency_report
        if state.consistency_check_note:
            st.warning(state.consistency_check_note)
        elif state.consistency_check_mode == "ai":
            st.caption("检查来源：本地 Qwen 剧情编辑")
        else:
            st.caption("检查来源：本地结构规则")
        metric_left, metric_right = st.columns(2)
        metric_left.metric("结构评分", f"{report.score}/100")
        metric_right.metric("检查状态", report.overall_status)
        st.write(report.summary)
        for issue in report.issues:
            message = f"**{issue.category}**：{issue.message}"
            if issue.suggestion:
                message += f"\n\n建议：{issue.suggestion}"
            if issue.severity == "warning":
                st.warning(message)
            elif issue.severity == "pass":
                st.success(message)
            else:
                st.info(message)

    st.divider()
    st.markdown("### 导出项目")
    st.caption("Markdown 适合继续编辑和分享；JSON 保留完整结构化数据，方便后续恢复或接入其他工具。")
    export_name = safe_export_filename(state.story_setup.title)
    markdown_data = export_project_markdown(state)
    json_data = export_project_json(state)
    markdown_col, json_col = st.columns(2)
    with markdown_col:
        st.download_button(
            "下载 Markdown 策划案",
            data=markdown_data.encode("utf-8-sig"),
            file_name=f"{export_name}_剧情策划案.md",
            mime="text/markdown; charset=utf-8",
            use_container_width=True,
        )
    with json_col:
        st.download_button(
            "下载 JSON 项目文件",
            data=json_data.encode("utf-8"),
            file_name=f"{export_name}_项目数据.json",
            mime="application/json; charset=utf-8",
            use_container_width=True,
        )

    if st.button("返回修改剧情脉络", use_container_width=True):
        _save_state(
            AppState(
                phase="outline",
                generation_mode=state.generation_mode,
                brief=state.brief,
                story_setup=state.story_setup,
                story_outline=state.story_outline,
            )
        )
        st.rerun()


def _split_lines(value: str) -> list[str]:
    """Turn a multiline editor value into non-empty entries."""
    return [line.strip() for line in value.splitlines() if line.strip()]


def _split_names(value: str) -> list[str]:
    """Accept both Chinese and ASCII commas in participant lists."""
    normalized = value.replace("，", ",").replace("、", ",")
    return [name.strip() for name in normalized.split(",") if name.strip()]


def _reset_app() -> None:
    """Clear the prototype workflow and return to the brief page."""
    st.session_state.clear()
    _save_state(AppState())
    st.rerun()


def _clear_outline_editor_state(event_count: int) -> None:
    """Drop widget caches so regenerated text appears immediately after rerun."""
    prefixes = ["opening", *(f"event_{index}" for index in range(1, event_count + 1))]
    suffixes = [
        "title",
        "cause",
        "participants",
        "event",
        "consequence",
        "change",
        "planted",
        "resolved",
        "revision",
    ]
    keys = [f"{prefix}_{suffix}" for prefix in prefixes for suffix in suffixes]
    keys.extend(
        [
            "outline_synopsis",
            "ending_title",
            "ending_trigger",
            "ending_outcome",
            "ending_protagonist_resolution",
            "ending_world_resolution",
            "ending_type",
        ]
    )
    for key in keys:
        st.session_state.pop(key, None)


if __name__ == "__main__":
    main()
