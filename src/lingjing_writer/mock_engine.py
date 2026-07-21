"""Deterministic mock generation for the Lingjing Writer prototype."""

from __future__ import annotations

from lingjing_writer.models import (
    CharacterProfile,
    ClueTrace,
    ConsistencyIssue,
    ConsistencyReport,
    PlotBeat,
    ProjectBrief,
    StoryEnding,
    StoryOutline,
    StoryOverview,
    StorySetup,
)


def generate_story_setup(brief: ProjectBrief) -> StorySetup:
    """Generate an editable story bible without calling an external API."""
    return StorySetup(
        title="潮痕协议",
        premise=(
            f"围绕“{brief.idea}”，一名失忆调查员必须在城市被永久封锁前，"
            "查明共享记忆失控的真相。"
        ),
        world_setting=(
            f"故事发生在近未来海雾都市“临湾”，整体属于{brief.genre}。"
            "居民通过公共网络保存重要记忆，但记忆正在跨越不同人的身份边界。"
        ),
        world_rules=(
            "记忆只能被转移，不能凭空复制；强行删除记忆会留下情绪残响；"
            "城市核心关闭后，所有未归档记忆将在黎明消失。"
        ),
        protagonist=CharacterProfile(
            name="沈雾",
            age=29,
            role="推动调查并承担最终选择的主角",
            archetype="理性调查者",
            personality="冷静、敏锐、不轻易信任他人",
            desire="找回缺失的三天记忆并阻止城市失控",
            motivation="她怀疑失踪的姐姐仍被困在共享记忆网络中",
            flaw="习惯独自承担责任，忽视同伴的情感与判断",
            relationship="故事主角",
            secret="她曾主动批准最初的记忆切割实验",
        ),
        npcs=[
            CharacterProfile(
                name="林岚",
                age=31,
                role="提供行动支援并挑战主角的独断",
                archetype="忠诚的旧搭档",
                personality="直接、重感情、行动先于分析",
                desire="让主角停止独自承担所有后果",
                motivation="曾因主角的决定失去一名队友",
                flaw="保护欲过强，容易隐瞒危险信息",
                relationship="前搭档，关系因旧案破裂",
                secret="一直保存着主角失忆前留下的私人录音",
            ),
            CharacterProfile(
                name="顾衡",
                age=46,
                role="制造制度阻力并揭示实验历史",
                archetype="秩序维护者",
                personality="克制、务实、擅长权衡群体代价",
                desire="在真相曝光前封闭整座城市",
                motivation="他认为少数人的牺牲可以避免更大的灾难",
                flaw="把人视为风险数字，低估情感反弹",
                relationship="主角的前上级和主要阻力",
                secret="他篡改过实验死亡名单",
            ),
            CharacterProfile(
                name="白榆",
                age=17,
                role="连接受害者视角并提供关键线索",
                archetype="异常记忆载体",
                personality="警惕、好奇、拥有强烈共情能力",
                desire="确认脑海中的童年究竟属于谁",
                motivation="她不愿自己的身份继续由陌生记忆定义",
                flaw="容易被他人的情绪残响影响判断",
                relationship="主角需要保护的重要证人",
                secret="她承载着主角姐姐最后一段完整记忆",
            ),
        ][: brief.npc_count],
        central_conflict=(
            "主角必须在公开实验真相、维持城市秩序和救回亲人记忆之间作出不可兼得的选择。"
        ),
        stakes="失败会导致全城身份认知崩解；成功也可能要求主角永久放弃最珍贵的记忆。",
        desired_ending=brief.ending_preference,
    )


def generate_story_outline(setup: StorySetup, event_count: int) -> StoryOutline:
    """Generate a causal beginning, two to four major events, and an ending."""
    if event_count not in (2, 3, 4):
        raise ValueError("主要事件数量只能是 2、3 或 4。")

    protagonist = setup.protagonist.name
    npc_names = [npc.name for npc in setup.npcs]
    npc_1 = npc_names[0]
    npc_2 = npc_names[min(1, len(npc_names) - 1)]
    npc_3 = npc_names[min(2, len(npc_names) - 1)]
    opening = PlotBeat(
        order=0,
        stage="opening",
        title="黎明前的陌生记忆",
        cause="临湾的记忆网络连续出现身份错位，城市即将在黎明进入永久封锁。",
        participants=[protagonist, npc_1],
        event=(
            f"{protagonist}在档案馆发现一段以自己身份签署的禁区记录，"
            f"{npc_1}带来封锁命令，两人决定抢在执行前寻找原始实验日志。"
        ),
        consequence="他们成为内部通缉目标，同时锁定了地下记忆中枢的位置。",
        character_change=f"{protagonist}第一次承认自己的失忆可能并非受害，而是主动选择。",
        clues_planted=["主角签署的禁区记录", "反复出现的海浪童谣"],
        clues_resolved=[],
    )

    events = [
        PlotBeat(
            order=1,
            stage="development",
            title="被篡改的死亡名单",
            cause="开头发现的禁区记录把调查指向顾衡控制的旧实验档案。",
            participants=[protagonist, npc_2],
            event=(
                f"{protagonist}与{npc_2}正面对峙，发现官方死亡名单少了一名实验对象。"
                "顾衡承认曾隐藏事故，却坚持封城是唯一能保护多数人的方案。"
            ),
            consequence=f"{protagonist}取得原始日志，但顾衡提前启动了城市核心的清除程序。",
            character_change="主角开始理解秩序立场的代价，却拒绝继续用隐瞒替所有人作决定。",
            clues_planted=["死亡名单中缺失的实验对象"],
            clues_resolved=["主角签署的禁区记录"],
        ),
        PlotBeat(
            order=2,
            stage="climax" if event_count == 2 else "development",
            title="记忆载体的身份",
            cause="原始日志显示，缺失的实验对象记忆仍寄存在一名城市居民体内。",
            participants=[protagonist, npc_3, npc_1],
            event=(
                f"众人找到{npc_3}，确认她保存着主角姐姐的最后记忆。"
                "姐姐留下的信息揭示：主角当年主动切断记忆，是为了阻止污染扩散。"
            ),
            consequence="主角恢复责任真相，也得知只有自己的核心记忆能中止清除程序。",
            character_change="主角从追求个人记忆完整，转向主动承担选择并信任同伴共同判断。",
            clues_planted=["关闭核心需要一份自愿交出的原始记忆"],
            clues_resolved=["死亡名单中缺失的实验对象", "反复出现的海浪童谣"],
        ),
    ]

    if event_count >= 3:
        events.append(
            PlotBeat(
                order=3,
                stage="climax" if event_count == 3 else "development",
                title="全城共同作证",
                cause="核心清除已无法撤回，主角必须决定由谁承担保存真相的代价。",
                participants=[protagonist, *npc_names],
                event=(
                    "主角不再独自牺牲，而是让三名同伴分别公开日志、保护记忆载体并稳定网络。"
                    "她进入核心交出自己的原始记忆，为全城争取一次知情选择。"
                ),
                consequence="清除程序停止，实验真相向全城公开，但主角开始失去与姐姐有关的记忆。",
                character_change="主角完成了从独自控制局面到相信共同承担的转变。",
                clues_planted=[],
                clues_resolved=["关闭核心需要一份自愿交出的原始记忆"],
            )
        )

    if event_count == 4:
        events.append(
            PlotBeat(
                order=4,
                stage="climax",
                title="黎明前的共同选择",
                cause="真相公开后，清除程序仍要求有人进入核心完成最后授权。",
                participants=[protagonist, *npc_names],
                event="众人根据各自掌握的信息重新制定计划，主角负责最终授权，同伴共同承担公开真相与稳定城市的责任。",
                consequence="核心停止清除，城市获得知情选择，但主角必须承受失去私人记忆的代价。",
                character_change="主角真正接受共同承担，而不再把牺牲视为个人英雄主义。",
                clues_planted=[],
                clues_resolved=["关闭核心需要一份自愿交出的原始记忆"],
            )
        )

    if event_count == 2:
        events[-1].clues_resolved.append("关闭核心需要一份自愿交出的原始记忆")
        events[-1].consequence += "众人立即分工公开日志并稳定网络，清除程序因此停止。"

    ending = StoryEnding(
        title="潮声仍在",
        trigger="主角交出自己的核心记忆，同时让同伴向全城公开原始实验日志。",
        outcome=(
            f"临湾停止封锁，居民开始在知情的基础上修复彼此被混淆的人生。"
            f"{protagonist}忘记了姐姐的面容，却仍会在听到海浪童谣时感到熟悉。"
        ),
        protagonist_resolution="她失去部分私人记忆，却学会让他人与自己共同承担真相。",
        world_resolution="记忆网络被改为自愿使用，旧实验接受公开调查，城市进入缓慢重建。",
        ending_type=_ending_type_from_preference(setup, event_count),
    )

    return StoryOutline(
        opening=opening,
        major_events=events,
        ending=ending,
        synopsis=(
            f"{protagonist}从一段陌生记忆出发，逐步发现自己既是事故调查者也是责任人。"
            "在同伴、制度维护者和记忆载体的推动下，她最终以个人记忆为代价，"
            "把决定城市未来的权利交还给所有居民。"
        ),
    )


def build_story_overview(setup: StorySetup, outline: StoryOutline) -> StoryOverview:
    """Build a concise timeline and character-function overview."""
    timeline = [
        f"开头｜{outline.opening.title}：{outline.opening.consequence}",
        *[
            f"事件 {beat.order}｜{beat.title}：{beat.consequence}"
            for beat in outline.major_events
        ],
        f"结局｜{outline.ending.title}：{outline.ending.outcome}",
    ]
    npc_functions = [f"{npc.name}（{npc.archetype}）：{npc.role}" for npc in setup.npcs]

    beats_with_locations = [
        (f"开头｜{outline.opening.title}", outline.opening),
        *[
            (f"事件 {beat.order}｜{beat.title}", beat)
            for beat in outline.major_events
        ],
    ]
    planted_locations: dict[str, list[str]] = {}
    resolved_locations: dict[str, list[str]] = {}
    for location, beat in beats_with_locations:
        for clue in beat.clues_planted:
            planted_locations.setdefault(clue, []).append(location)
        for clue in beat.clues_resolved:
            resolved_locations.setdefault(clue, []).append(location)
    clue_payoff = [
        ClueTrace(
            content=clue,
            planted_at=locations,
            resolved_at=resolved_locations.get(clue, []),
            status="resolved" if resolved_locations.get(clue) else "unresolved",
        )
        for clue, locations in planted_locations.items()
    ]

    return StoryOverview(
        logline=f"在{setup.world_setting}中，{setup.protagonist.name}必须面对：{setup.central_conflict}",
        timeline=timeline,
        protagonist_arc=(
            f"{setup.protagonist.name}起初因“{setup.protagonist.flaw}”而独自行动，"
            f"最终{outline.ending.protagonist_resolution}"
        ),
        npc_functions=npc_functions,
        clue_payoff=clue_payoff,
    )


def run_consistency_check(
    setup: StorySetup,
    outline: StoryOutline,
) -> ConsistencyReport:
    """Run deterministic structural checks that mimic a script-editor review."""
    issues: list[ConsistencyIssue] = []
    valid_names = {setup.protagonist.name, *(npc.name for npc in setup.npcs)}
    beats = [outline.opening, *outline.major_events]

    unknown_names = {
        name for beat in beats for name in beat.participants if name not in valid_names
    }
    if unknown_names:
        issues.append(
            ConsistencyIssue(
                severity="warning",
                category="角色连续性",
                message=f"事件中出现了未在故事设定登记的角色：{', '.join(sorted(unknown_names))}。",
                suggestion="将角色补充到 NPC 设定，或改用已有角色。",
            )
        )
    else:
        issues.append(
            ConsistencyIssue(
                severity="pass",
                category="角色连续性",
                message="所有事件参与者都能在故事设定中找到。",
            )
        )

    missing_causality = [beat.title for beat in beats if not beat.cause or not beat.consequence]
    if missing_causality:
        issues.append(
            ConsistencyIssue(
                severity="warning",
                category="因果链",
                message=f"这些事件缺少原因或后果：{', '.join(missing_causality)}。",
                suggestion="为每个事件补充由上一阶段触发的原因，以及影响下一阶段的结果。",
            )
        )
    else:
        issues.append(
            ConsistencyIssue(
                severity="pass",
                category="因果链",
                message="开头与主要事件均包含明确的原因和后果。",
            )
        )

    planted = {clue for beat in beats for clue in beat.clues_planted}
    resolved = {clue for beat in beats for clue in beat.clues_resolved}
    unresolved = planted - resolved
    if unresolved:
        issues.append(
            ConsistencyIssue(
                severity="warning",
                category="伏笔回收",
                message=f"仍有 {len(unresolved)} 个伏笔未回收：{', '.join(sorted(unresolved))}。",
                suggestion="在高潮或结局中回收，或者删除不再服务主题的伏笔。",
            )
        )
    else:
        issues.append(
            ConsistencyIssue(
                severity="pass",
                category="伏笔回收",
                message="当前登记的伏笔均已在主要事件中得到回收。",
            )
        )

    if setup.protagonist.desire not in outline.synopsis:
        issues.append(
            ConsistencyIssue(
                severity="info",
                category="主角目标",
                message="总梗概没有直接复述主角欲望，但人物转变和结局方向能够对应核心冲突。",
                suggestion="接入真实 AI 后，可要求总梗概显式说明主角目标如何发生变化。",
            )
        )

    warning_count = sum(issue.severity == "warning" for issue in issues)
    score = max(0, 96 - warning_count * 18)
    return ConsistencyReport(
        overall_status="needs_attention" if warning_count else "passed",
        score=score,
        summary=(
            "剧情骨架结构完整，可继续细化为任务、关卡或对话。"
            if warning_count == 0
            else "剧情脉络已形成，但建议先处理警告项再展开正文。"
        ),
        issues=issues,
    )


def _ending_type_from_preference(setup: StorySetup, event_count: int) -> str:
    """Map free-form preference text to a valid mock ending category."""
    preference_text = setup.desired_ending
    if "悲剧" in preference_text:
        return "tragic"
    if "开放" in preference_text:
        return "open"
    if "希望" in preference_text or "圆满" in preference_text:
        return "hopeful"
    return "bittersweet" if event_count == 3 else "hopeful"
