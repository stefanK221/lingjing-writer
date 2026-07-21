"""Unit tests for selecting the real or demo generation engine."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from lingjing_writer.generation_service import generate_story_setup  # noqa: E402
from lingjing_writer.models import ProjectBrief, StorySetup  # noqa: E402


class GenerationServiceTests(unittest.TestCase):
    """Verify that local generation is the explicit default path in state."""

    def setUp(self) -> None:
        self.brief = ProjectBrief(
            genre="东方奇幻",
            theme="传统与选择",
            tone="神秘",
            idea="铸钟师发现古钟封存着被删除的梦",
            event_count=2,
            ending_preference="苦涩但有希望",
        )

    @patch("lingjing_writer.generation_service.ollama_engine.generate_story_setup")
    def test_local_mode_routes_to_ollama(self, mocked_generate: object) -> None:
        expected = _minimal_setup()
        mocked_generate.return_value = expected  # type: ignore[attr-defined]

        result = generate_story_setup(self.brief, "local_ai")

        self.assertEqual(result, expected)
        mocked_generate.assert_called_once_with(self.brief)  # type: ignore[attr-defined]


def _minimal_setup() -> StorySetup:
    """Build a valid compact setup for routing tests."""
    character = {
        "name": "钟遥",
        "age": 24,
        "role": "主角",
        "archetype": "铸钟师",
        "personality": "谨慎",
        "desire": "找回梦境",
        "motivation": "追查真相",
        "flaw": "不信任他人",
        "relationship": "故事主角",
        "secret": "曾打开禁钟",
    }
    npc = {**character, "name": "闻笙", "role": "引路人", "relationship": "主角导师"}
    return StorySetup(
        title="梦钟",
        premise="铸钟师追查被删除的梦。",
        world_setting="古钟保存梦境的王朝。",
        world_rules="梦只能被钟保存一次。",
        protagonist=character,
        npcs=[npc],
        central_conflict="真相与王朝秩序冲突。",
        stakes="失败会永远失去梦。",
        desired_ending="苦涩但有希望",
    )


if __name__ == "__main__":
    unittest.main()
