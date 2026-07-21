"""Tests for portable story project exports."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from lingjing_writer.exporters import (  # noqa: E402
    export_project_json,
    export_project_markdown,
    safe_export_filename,
)
from lingjing_writer.mock_engine import (  # noqa: E402
    build_story_overview,
    generate_story_outline,
    generate_story_setup,
    run_consistency_check,
)
from lingjing_writer.models import AppState, ProjectBrief  # noqa: E402


class ExporterTests(unittest.TestCase):
    """Verify that completed projects remain readable and round-trippable."""

    def setUp(self) -> None:
        brief = ProjectBrief(
            genre="科幻悬疑",
            theme="身份与责任",
            tone="克制而紧张",
            idea="一座共享记忆的城市开始出现身份错位",
            event_count=2,
            npc_count=2,
            ending_preference="苦涩但有希望",
        )
        setup = generate_story_setup(brief)
        outline = generate_story_outline(setup, brief.event_count)
        self.state = AppState(
            phase="overview",
            generation_mode="mock",
            brief=brief,
            story_setup=setup,
            story_outline=outline,
            overview=build_story_overview(setup, outline),
            consistency_report=run_consistency_check(setup, outline),
        )

    def test_json_export_round_trips_through_app_state(self) -> None:
        exported = export_project_json(self.state)
        restored = AppState.model_validate(json.loads(exported))

        self.assertEqual(restored.story_setup.title, self.state.story_setup.title)
        self.assertEqual(len(restored.story_outline.major_events), 2)

    def test_new_consistency_metadata_is_backward_compatible(self) -> None:
        legacy_data = self.state.model_dump(
            exclude={"consistency_check_mode", "consistency_check_note"}
        )
        restored = AppState.model_validate(legacy_data)

        self.assertIsNone(restored.consistency_check_mode)
        self.assertEqual(restored.consistency_check_note, "")

    def test_markdown_export_contains_planning_sections(self) -> None:
        exported = export_project_markdown(self.state)

        self.assertIn("## 完整剧情脉络", exported)
        self.assertIn("## 一致性检查", exported)
        self.assertIn(self.state.story_setup.title, exported)

    def test_incomplete_project_cannot_be_exported(self) -> None:
        with self.assertRaisesRegex(ValueError, "尚未完成"):
            export_project_json(AppState())

    def test_filename_removes_windows_reserved_characters(self) -> None:
        self.assertEqual(safe_export_filename('梦境:第一章/终局?'), "梦境_第一章_终局")


if __name__ == "__main__":
    unittest.main()
