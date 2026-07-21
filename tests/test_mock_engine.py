"""End-to-end tests for the deterministic mock planning workflow."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from lingjing_writer.mock_engine import (  # noqa: E402
    build_story_overview,
    generate_story_outline,
    generate_story_setup,
    run_consistency_check,
)
from lingjing_writer.models import ProjectBrief  # noqa: E402


class MockWorkflowTests(unittest.TestCase):
    """Verify both supported outline lengths and final planning artifacts."""

    def _brief(self, event_count: int) -> ProjectBrief:
        return ProjectBrief(
            genre="科幻悬疑",
            theme="身份与责任",
            tone="克制而紧张",
            idea="一座共享记忆的城市开始出现身份错位",
            event_count=event_count,
            ending_preference="苦涩但有希望",
        )

    def test_three_event_workflow_reaches_complete_overview(self) -> None:
        brief = self._brief(3)
        setup = generate_story_setup(brief)
        outline = generate_story_outline(setup, brief.event_count)
        overview = build_story_overview(setup, outline)
        report = run_consistency_check(setup, outline)

        self.assertEqual(len(outline.major_events), 3)
        self.assertEqual(len(overview.timeline), 5)
        self.assertEqual(report.overall_status, "passed")
        self.assertFalse(any(item.status == "unresolved" for item in overview.clue_payoff))
        self.assertTrue(all(item.planted_at for item in overview.clue_payoff))
        self.assertTrue(all(item.resolved_at for item in overview.clue_payoff))

    def test_two_event_workflow_reaches_complete_overview(self) -> None:
        brief = self._brief(2)
        setup = generate_story_setup(brief)
        outline = generate_story_outline(setup, brief.event_count)
        overview = build_story_overview(setup, outline)

        self.assertEqual(len(outline.major_events), 2)
        self.assertEqual(len(overview.timeline), 4)
        self.assertEqual(outline.major_events[-1].stage, "climax")

    def test_invalid_event_count_is_rejected(self) -> None:
        setup = generate_story_setup(self._brief(3))

        with self.assertRaisesRegex(ValueError, "2、3 或 4"):
            generate_story_outline(setup, 5)

    def test_four_event_workflow_supports_one_npc(self) -> None:
        brief = ProjectBrief(
            genre="东方奇幻",
            theme="成长与代价",
            tone="艰辛成长",
            idea="铸钟师发现古钟保存着被删除的梦境",
            event_count=4,
            npc_count=1,
            ending_preference="希望结局",
        )
        setup = generate_story_setup(brief)
        outline = generate_story_outline(setup, brief.event_count)

        self.assertEqual(len(setup.npcs), 1)
        self.assertEqual(len(outline.major_events), 4)
        self.assertEqual(outline.major_events[-1].stage, "climax")


if __name__ == "__main__":
    unittest.main()
