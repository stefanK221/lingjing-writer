"""Local Ollama client for structured Chinese story generation."""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from typing import TypeVar
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from pydantic import BaseModel, ValidationError

from .models import ConsistencyReport, ProjectBrief, StoryOutline, StorySetup


OLLAMA_URL = os.getenv("LINGJING_OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("LINGJING_OLLAMA_MODEL", "lingjing-qwen")
OLLAMA_EXE = Path(
    os.getenv("LINGJING_OLLAMA_EXE", r"D:\LingjingAI\Ollama\app\ollama.exe")
)
OLLAMA_HOME = Path(
    os.getenv("LINGJING_OLLAMA_HOME", r"D:\LingjingAI\Ollama\config-home")
)
OLLAMA_MODELS = Path(
    os.getenv("LINGJING_OLLAMA_MODELS", r"D:\LingjingAI\Ollama\models")
)
OLLAMA_LOCAL_APPDATA = Path(
    os.getenv(
        "LINGJING_OLLAMA_LOCAL_APPDATA",
        str(OLLAMA_HOME / "AppData" / "Local"),
    )
)

TModel = TypeVar("TModel", bound=BaseModel)


class LocalAIError(RuntimeError):
    """A user-facing failure raised by the local model service."""


def ensure_ollama_running(wait_seconds: float = 12.0) -> None:
    """Start the D-drive Ollama service when it is not already reachable."""
    if _server_is_ready():
        return
    if not OLLAMA_EXE.is_file():
        raise LocalAIError(f"未找到 Ollama：{OLLAMA_EXE}")

    OLLAMA_HOME.mkdir(parents=True, exist_ok=True)
    OLLAMA_MODELS.mkdir(parents=True, exist_ok=True)
    OLLAMA_LOCAL_APPDATA.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["USERPROFILE"] = str(OLLAMA_HOME)
    env["LOCALAPPDATA"] = str(OLLAMA_LOCAL_APPDATA)
    env["OLLAMA_MODELS"] = str(OLLAMA_MODELS)
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        subprocess.Popen(  # noqa: S603 - executable path is locally configured
            [str(OLLAMA_EXE), "serve"],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creation_flags,
        )
    except OSError as error:
        raise LocalAIError(f"Ollama 启动失败：{error}") from error

    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        if _server_is_ready():
            return
        time.sleep(0.4)
    raise LocalAIError("Ollama 启动超时，请确认 11434 端口未被其他程序占用。")


def generate_story_setup(brief: ProjectBrief) -> StorySetup:
    """Generate an editable story bible from the designer's brief."""
    prompt = f"""
你是一名资深游戏剧情策划。请扩写项目简报，而不是另写一个故事。
【不可替换的原始创意】{brief.idea}
要求：
1. 标题、前提、世界观、冲突和角色必须直接围绕“不可替换的原始创意”；不得替换其中的主角身份、核心奇物或关键现象。
2. 所有内容使用简体中文，避免套用常见示例和现成作品名称。
3. 主角必须有明确年龄、欲望、动机、缺陷和秘密。
4. 必须恰好生成 {brief.npc_count} 名功能不同的 NPC，角色姓名不可重复。
5. 世界规则必须具体，核心冲突应能支撑完整的开头、中段和结局。
6. 输出前自检：如果删除原始创意后结果仍然成立，说明内容过于通用，必须重写。
7. 只返回符合给定 JSON Schema 的 JSON，不要附加说明。

项目简报：
{brief.model_dump_json(indent=2)}

再次确认，必须扩写且不得替换的原始创意是：{brief.idea}
""".strip()
    setup = _request_structured("生成故事设定", prompt, StorySetup, temperature=0.85)
    if len(setup.npcs) != brief.npc_count:
        raise LocalAIError(
            f"模型返回了 {len(setup.npcs)} 名 NPC，但要求是 {brief.npc_count} 名，请重试。"
        )
    return setup


def generate_story_outline(setup: StorySetup, event_count: int) -> StoryOutline:
    """Generate a causal opening, requested major events, and one ending."""
    if event_count not in (2, 3, 4):
        raise ValueError("主要事件数量只能是 2、3 或 4。")
    prompt = f"""
你是一名游戏叙事总监。请严格依据已确认的故事设定设计完整剧情脉络。
要求：
1. 所有内容使用简体中文，不得擅自修改角色姓名、年龄和世界规则。
2. opening.order 必须为 0，opening.stage 必须为 opening。
3. major_events 必须恰好生成 {event_count} 个，order 从 1 连续递增；最后一个事件的 stage 为 climax。
4. 每个事件都写清“上一步原因 -> 具体事件 -> 推动下一步的后果”，并体现人物变化。
5. 伏笔名称前后一致；重要伏笔应在高潮前后得到回收。
6. 结局必须由最后一个事件直接触发，并回应主题、主角欲望与核心冲突。
7. 只返回符合给定 JSON Schema 的 JSON，不要附加说明。

已确认的故事设定：
{setup.model_dump_json(indent=2)}
""".strip()
    outline = _request_structured("生成剧情脉络", prompt, StoryOutline, temperature=0.8)
    if len(outline.major_events) != event_count:
        raise LocalAIError(
            f"模型返回了 {len(outline.major_events)} 个主要事件，但要求是 {event_count} 个，请重试。"
        )
    return outline


def regenerate_story_outline(
    setup: StorySetup,
    current_outline: StoryOutline,
    locked_event_count: int,
    instruction: str,
) -> StoryOutline:
    """Keep edited events and regenerate only their downstream consequences."""
    event_count = len(current_outline.major_events)
    if not 1 <= locked_event_count <= event_count:
        raise ValueError("至少需要锁定 1 个主要事件。")
    locked_events = current_outline.major_events[:locked_event_count]
    prompt = f"""
你是一名游戏叙事总监。编剧已经修改并确认了开头及前 {locked_event_count} 个主要事件。
请保留这些内容的事实、角色行动和结果，以它们为新的既定前提，重写后续事件、结局与总梗概。
要求：
1. 使用简体中文，不得修改故事设定中的角色姓名、年龄和世界规则。
2. major_events 总数仍必须恰好为 {event_count}，order 从 1 连续递增。
3. 前 {locked_event_count} 个事件会由系统强制保留；你生成的后续内容必须承接其 consequence。
4. 最后一个事件 stage 为 climax，结局由它直接触发。
5. 编剧的额外要求：{instruction or '强化因果关系和人物变化，并适度拓写关键细节。'}
6. 只返回 JSON。

故事设定：
{setup.model_dump_json(indent=2)}

锁定的开头：
{current_outline.opening.model_dump_json(indent=2)}

锁定的主要事件：
{json.dumps([beat.model_dump() for beat in locked_events], ensure_ascii=False, indent=2)}

当前完整脉络仅供理解后续问题，不要机械照抄：
{current_outline.model_dump_json(indent=2)}
""".strip()
    generated = _request_structured(
        "重写后续剧情", prompt, StoryOutline, temperature=0.78
    )
    if len(generated.major_events) != event_count:
        raise LocalAIError(
            f"模型返回了 {len(generated.major_events)} 个主要事件，但要求是 {event_count} 个。"
        )
    merged_events = [*locked_events, *generated.major_events[locked_event_count:]]
    return StoryOutline.model_validate(
        generated.model_copy(
            update={"opening": current_outline.opening, "major_events": merged_events}
        ).model_dump()
    )


def run_consistency_check(setup: StorySetup, outline: StoryOutline) -> ConsistencyReport:
    """Ask the model to review the confirmed outline like a script editor."""
    prompt = f"""
你是一名严谨的游戏剧情编辑，请检查下列故事设定和剧情脉络的一致性。
重点检查：角色动机、因果链、世界规则、时间顺序、伏笔回收、结局是否回应冲突。
评分必须为 0 到 100；发现问题时 severity 使用 warning，改进项使用 info，成立项可使用 pass。
overall_status 有 warning 时为 needs_attention，否则为 passed。
建议必须具体可执行，不要重写整个故事。只返回符合 JSON Schema 的 JSON。

故事设定：
{setup.model_dump_json(indent=2)}

剧情脉络：
{outline.model_dump_json(indent=2)}
""".strip()
    return _request_structured("检查剧情一致性", prompt, ConsistencyReport, temperature=0.25)


def _request_structured(
    task_name: str,
    prompt: str,
    response_model: type[TModel],
    temperature: float,
) -> TModel:
    """Call Ollama with a Pydantic JSON schema and validate the response."""
    ensure_ollama_running()
    template_text = json.dumps(
        _response_template(response_model), ensure_ascii=False, indent=2
    )
    structured_prompt = (
        f"{prompt}\n\n请严格按以下扁平示例填写，保留全部字段名，不要照抄占位文字：\n"
        f"{template_text}\n\n再次强调：内容必须围绕本次任务中的原始创意。"
    )
    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        # JSON mode follows the creative brief more reliably on this local Q4 model
        # than grammar-constrained decoding with a deeply nested schema.
        "format": "json",
        "think": False,
        "system": "你是灵境编剧台的剧情策划引擎，输出必须准确、连贯并严格符合 JSON Schema。",
        "prompt": structured_prompt,
        "options": {"temperature": temperature, "num_ctx": 8192},
    }

    last_error: Exception | None = None
    for attempt in range(2):
        try:
            data = _post_json("/api/generate", payload, timeout=360)
            content = data["response"]
            return response_model.model_validate_json(content)
        except (KeyError, TypeError, ValidationError, json.JSONDecodeError) as error:
            last_error = error
            payload["prompt"] = (
                f"{structured_prompt}\n\n上一次输出未通过结构校验：{error}。"
                "请重新生成，并仅返回完整、合法的 JSON。"
            )
        except (HTTPError, URLError, TimeoutError, OSError) as error:
            raise LocalAIError(f"{task_name}失败：无法连接本地模型（{error}）") from error

    raise LocalAIError(f"{task_name}失败：模型输出未通过数据校验（{last_error}）")


def _server_is_ready() -> bool:
    """Return whether Ollama's version endpoint responds quickly."""
    try:
        request = Request(f"{OLLAMA_URL}/api/version", method="GET")
        with urlopen(request, timeout=1.5) as response:  # noqa: S310 - fixed local URL
            return response.status == 200
    except (HTTPError, URLError, TimeoutError, OSError):
        return False


def _response_template(response_model: type[BaseModel]) -> dict[str, object]:
    """Return a compact example that small local models follow more reliably."""
    character = {
        "name": "角色姓名",
        "age": 25,
        "role": "剧情功能",
        "archetype": "角色类型",
        "personality": "性格",
        "desire": "表层目标",
        "motivation": "深层动机",
        "flaw": "人物缺陷",
        "relationship": "与主角关系",
        "secret": "秘密",
    }
    beat = {
        "order": 1,
        "stage": "development",
        "title": "事件标题",
        "cause": "由上一步触发的原因",
        "participants": ["已登记角色姓名"],
        "event": "具体事件",
        "consequence": "推动下一步的后果",
        "character_change": "人物变化",
        "clues_planted": ["埋下的伏笔"],
        "clues_resolved": ["回收的伏笔"],
    }
    templates: dict[type[BaseModel], dict[str, object]] = {
        StorySetup: {
            "title": "故事标题",
            "premise": "一句话前提",
            "world_setting": "世界观",
            "world_rules": "具体世界规则",
            "protagonist": character,
            "npcs": [{**character, "name": "NPC 姓名", "role": "NPC 剧情功能"}],
            "central_conflict": "核心冲突",
            "stakes": "成功与失败的代价",
            "desired_ending": "期望结局方向",
        },
        StoryOutline: {
            "opening": {**beat, "order": 0, "stage": "opening"},
            "major_events": [beat],
            "ending": {
                "title": "结局标题",
                "trigger": "触发行动",
                "outcome": "最终结果",
                "protagonist_resolution": "主角落点",
                "world_resolution": "世界落点",
                "ending_type": "hopeful",
            },
            "synopsis": "完整故事梗概",
        },
        ConsistencyReport: {
            "overall_status": "needs_attention",
            "score": 80,
            "summary": "总体审稿结论",
            "issues": [
                {
                    "severity": "warning",
                    "category": "问题类别",
                    "message": "具体问题",
                    "suggestion": "可执行修改建议",
                }
            ],
        },
    }
    try:
        return templates[response_model]
    except KeyError as error:
        raise TypeError(f"没有为 {response_model.__name__} 配置 JSON 模板。") from error


def _post_json(path: str, payload: dict[str, object], timeout: float) -> dict[str, object]:
    """POST JSON to the fixed local Ollama endpoint."""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(
        f"{OLLAMA_URL}{path}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=timeout) as response:  # noqa: S310 - fixed local URL
        return json.loads(response.read().decode("utf-8"))
