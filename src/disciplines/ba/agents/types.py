"""Domain models for epics and user stories."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Epic(BaseModel):
    epic_id: str = Field(description="Unique epic identifier, e.g. EPIC-001")
    title: str
    goal: str
    business_value: str
    scope: str
    success_metrics: list[str]
    dependencies: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)


class UserStory(BaseModel):
    story_id: str = Field(description="Unique story identifier, e.g. US-001-01")
    epic_id: str
    title: str
    role: str
    action: str
    benefit: str
    priority: Literal["Must Have", "Should Have", "Could Have", "Won't Have"]
    acceptance_criteria: list[str]
    notes: str = ""
