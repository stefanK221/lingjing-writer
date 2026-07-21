"""Route generation requests to local AI or the deterministic demo engine."""

from __future__ import annotations

from typing import Literal

from . import mock_engine, ollama_engine
from .models import ConsistencyReport, ProjectBrief, StoryOutline, StorySetup

GenerationMode = Literal["local_ai", "mock"]


def generate_story_setup(brief: ProjectBrief, mode: GenerationMode) -> StorySetup:
    """Generate a story bible with the selected engine."""
    if mode == "local_ai":
        return ollama_engine.generate_story_setup(brief)
    return mock_engine.generate_story_setup(brief)


def generate_story_outline(
    setup: StorySetup, event_count: int, mode: GenerationMode
) -> StoryOutline:
    """Generate a complete outline with the selected engine."""
    if mode == "local_ai":
        return ollama_engine.generate_story_outline(setup, event_count)
    return mock_engine.generate_story_outline(setup, event_count)


def regenerate_story_outline(
    setup: StorySetup,
    current_outline: StoryOutline,
    locked_event_count: int,
    instruction: str,
    mode: GenerationMode,
) -> StoryOutline:
    """Preserve edited beats and rewrite only the downstream outline."""
    if mode == "local_ai":
        return ollama_engine.regenerate_story_outline(
            setup, current_outline, locked_event_count, instruction
        )
    replacement = mock_engine.generate_story_outline(
        setup, len(current_outline.major_events)
    )
    replacement.major_events[:locked_event_count] = current_outline.major_events[
        :locked_event_count
    ]
    replacement.opening = current_outline.opening
    return StoryOutline.model_validate(replacement.model_dump())


def run_consistency_check(
    setup: StorySetup, outline: StoryOutline, mode: GenerationMode
) -> ConsistencyReport:
    """Review a complete outline with the selected engine."""
    if mode == "local_ai":
        return ollama_engine.run_consistency_check(setup, outline)
    return mock_engine.run_consistency_check(setup, outline)
