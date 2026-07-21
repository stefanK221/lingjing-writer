"""Pydantic data models for the Lingjing Writer planning prototype."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class ProjectBrief(BaseModel):
    """The creative direction supplied by the narrative designer."""

    genre: str = Field(..., min_length=1, description="Game genre or story category.")
    theme: str = Field(..., min_length=1, description="Core thematic question.")
    tone: str = Field(..., min_length=1, description="Desired player experience and tone.")
    idea: str = Field(..., min_length=5, description="Original story idea.")
    event_count: int = Field(3, ge=2, le=4, description="Number of major middle events.")
    npc_count: int = Field(3, ge=1, le=5, description="Number of major NPCs.")
    ending_preference: str = Field(..., min_length=1, description="Preferred ending direction.")

    @field_validator("genre", "theme", "tone", "idea", "ending_preference")
    @classmethod
    def strip_text(cls, value: str) -> str:
        """Remove accidental whitespace before validation and storage."""
        return value.strip()


class CharacterProfile(BaseModel):
    """Editable character information kept in the story bible."""

    name: str = Field(..., min_length=1)
    age: int = Field(..., ge=0, le=200)
    role: str = Field(..., min_length=1, description="Narrative function in the story.")
    archetype: str = Field(..., min_length=1, description="Character type or archetype.")
    personality: str = Field(..., min_length=1)
    desire: str = Field(..., min_length=1, description="What the character consciously wants.")
    motivation: str = Field(..., min_length=1, description="Why the character wants it.")
    flaw: str = Field(..., min_length=1)
    relationship: str = Field(..., min_length=1, description="Relationship to the protagonist.")
    secret: str = Field(default="", description="Hidden information; may be empty.")


class StorySetup(BaseModel):
    """The user-confirmed story bible used for all later generation."""

    title: str = Field(..., min_length=1)
    premise: str = Field(..., min_length=1)
    world_setting: str = Field(..., min_length=1)
    world_rules: str = Field(..., min_length=1)
    protagonist: CharacterProfile
    npcs: list[CharacterProfile] = Field(..., min_length=1, max_length=5)
    central_conflict: str = Field(..., min_length=1)
    stakes: str = Field(..., min_length=1)
    desired_ending: str = Field(..., min_length=1)

    @field_validator("world_rules", mode="before")
    @classmethod
    def normalize_world_rules(cls, value: object) -> object:
        """Accept the rule lists commonly returned by local language models."""
        if isinstance(value, list):
            return "；".join(str(item).strip() for item in value if str(item).strip())
        return value

    @model_validator(mode="after")
    def character_names_must_be_unique(self) -> "StorySetup":
        """Avoid ambiguous references when events list their participants."""
        names = [self.protagonist.name, *(npc.name for npc in self.npcs)]
        normalized = [name.strip().casefold() for name in names]
        if len(normalized) != len(set(normalized)):
            raise ValueError("主角和 NPC 的名字不能重复。")
        return self


class PlotBeat(BaseModel):
    """One causal beat in the complete story outline."""

    order: int = Field(..., ge=0)
    stage: Literal["opening", "development", "climax"]
    title: str = Field(..., min_length=1)
    cause: str = Field(..., min_length=1)
    participants: list[str] = Field(..., min_length=1)
    event: str = Field(..., min_length=1)
    consequence: str = Field(..., min_length=1)
    character_change: str = Field(..., min_length=1)
    clues_planted: list[str] = Field(default_factory=list)
    clues_resolved: list[str] = Field(default_factory=list)


class StoryEnding(BaseModel):
    """The planned ending and its impact on character and world."""

    title: str = Field(..., min_length=1)
    trigger: str = Field(..., min_length=1)
    outcome: str = Field(..., min_length=1)
    protagonist_resolution: str = Field(..., min_length=1)
    world_resolution: str = Field(..., min_length=1)
    ending_type: Literal["hopeful", "bittersweet", "tragic", "open"]


class StoryOutline(BaseModel):
    """A full beginning-middle-ending outline."""

    opening: PlotBeat
    major_events: list[PlotBeat] = Field(..., min_length=2, max_length=4)
    ending: StoryEnding
    synopsis: str = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_beat_order(self) -> "StoryOutline":
        """Keep event order deterministic for display and later API prompts."""
        expected = list(range(1, len(self.major_events) + 1))
        actual = [beat.order for beat in self.major_events]
        if actual != expected:
            raise ValueError("主要事件的顺序必须从 1 连续递增。")
        return self


class StoryOverview(BaseModel):
    """Compact planning view created after the outline is confirmed."""

    logline: str = Field(..., min_length=1)
    timeline: list[str] = Field(..., min_length=4)
    protagonist_arc: str = Field(..., min_length=1)
    npc_functions: list[str] = Field(default_factory=list)
    clue_payoff: list["ClueTrace"] = Field(default_factory=list)


class ClueTrace(BaseModel):
    """Where one clue is introduced and later paid off."""

    content: str = Field(..., min_length=1)
    planted_at: list[str] = Field(default_factory=list)
    resolved_at: list[str] = Field(default_factory=list)
    status: Literal["resolved", "unresolved"]


class ConsistencyIssue(BaseModel):
    """One finding produced by the mock script-editor pass."""

    severity: Literal["pass", "info", "warning"]
    category: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)
    suggestion: str = Field(default="")


class ConsistencyReport(BaseModel):
    """Consistency check result for the full outline."""

    overall_status: Literal["passed", "needs_attention"]
    score: int = Field(..., ge=0, le=100)
    summary: str = Field(..., min_length=1)
    issues: list[ConsistencyIssue] = Field(default_factory=list)


class AppState(BaseModel):
    """Serializable application state stored in the Streamlit session."""

    phase: Literal["brief", "setup", "outline", "overview"] = "brief"
    generation_mode: Literal["local_ai", "mock"] = "local_ai"
    brief: ProjectBrief | None = None
    story_setup: StorySetup | None = None
    story_outline: StoryOutline | None = None
    overview: StoryOverview | None = None
    consistency_report: ConsistencyReport | None = None
    consistency_check_mode: Literal["ai", "structural"] | None = None
    consistency_check_note: str = ""
