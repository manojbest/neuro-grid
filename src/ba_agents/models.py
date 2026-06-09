"""Pydantic models and in-memory store for Epics and User Stories."""

from __future__ import annotations

from pathlib import Path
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


class WorkItemStore:
    """Shared store agents use via tools to persist structured work items."""

    def __init__(self, output_dir: Path | None = None) -> None:
        self.output_dir = Path(output_dir) if output_dir is not None else None
        self.epics: list[Epic] = []
        self.stories: list[UserStory] = []

    def add_epic(self, epic: Epic) -> str:
        if any(e.epic_id == epic.epic_id for e in self.epics):
            raise ValueError(f"Epic {epic.epic_id} already exists")
        self.epics.append(epic)
        return f"Saved epic {epic.epic_id}: {epic.title}"

    def add_story(self, story: UserStory) -> str:
        if not any(e.epic_id == story.epic_id for e in self.epics):
            raise ValueError(f"Epic {story.epic_id} not found. Create the epic first.")
        if any(s.story_id == story.story_id for s in self.stories):
            raise ValueError(f"Story {story.story_id} already exists")
        self.stories.append(story)
        return f"Saved story {story.story_id}: {story.title}"

    def list_epics(self) -> list[dict]:
        return [e.model_dump() for e in self.epics]

    def list_stories(self, epic_id: str | None = None) -> list[dict]:
        stories = self.stories if epic_id is None else [s for s in self.stories if s.epic_id == epic_id]
        return [s.model_dump() for s in stories]

    def validate(self) -> dict:
        issues: list[str] = []
        if not self.epics:
            issues.append("No epics generated")
        if not self.stories:
            issues.append("No user stories generated")

        epic_ids = {e.epic_id for e in self.epics}

        for epic in self.epics:
            if not epic.epic_id.startswith("EPIC-"):
                issues.append(f"{epic.epic_id}: epic_id must start with EPIC-")
            if len(epic.success_metrics) < 1:
                issues.append(f"{epic.epic_id}: needs at least one success metric")

        story_epic_ids = {s.epic_id for s in self.stories}
        orphan_epics = epic_ids - story_epic_ids
        for epic_id in sorted(orphan_epics):
            issues.append(f"{epic_id}: has no user stories")

        for story in self.stories:
            if story.epic_id not in epic_ids:
                issues.append(f"{story.story_id}: references missing epic {story.epic_id}")
            if not story.story_id.startswith("US-"):
                issues.append(f"{story.story_id}: story_id must start with US-")
            if len(story.acceptance_criteria) < 2:
                issues.append(f"{story.story_id}: needs at least two acceptance criteria")

        return {
            "valid": len(issues) == 0,
            "epic_count": len(self.epics),
            "story_count": len(self.stories),
            "issues": issues,
        }

    def render_markdown(self) -> str:
        sections: list[str] = ["# Generated Epics and User Stories\n"]

        for epic in self.epics:
            sections.append(f"## Epic: {epic.title}")
            sections.append(f"**Epic ID:** {epic.epic_id}")
            sections.append(f"**Goal:** {epic.goal}")
            sections.append(f"**Business Value:** {epic.business_value}")
            sections.append(f"**Scope:** {epic.scope}")
            sections.append("**Success Metrics:**")
            sections.extend(f"- {metric}" for metric in epic.success_metrics)
            if epic.dependencies:
                sections.append("**Dependencies:**")
                sections.extend(f"- {dep}" for dep in epic.dependencies)
            if epic.out_of_scope:
                sections.append("**Out of Scope:**")
                sections.extend(f"- {item}" for item in epic.out_of_scope)
            sections.append("")

            epic_stories = [s for s in self.stories if s.epic_id == epic.epic_id]
            for story in epic_stories:
                sections.append(f"### User Story: {story.title}")
                sections.append(f"**Story ID:** {story.story_id}")
                sections.append(f"**Epic:** {story.epic_id}")
                sections.append(f"**As a** {story.role}")
                sections.append(f"**I want** {story.action}")
                sections.append(f"**So that** {story.benefit}")
                sections.append(f"**Priority:** {story.priority}")
                sections.append("**Acceptance Criteria:**")
                sections.extend(f"- {ac}" for ac in story.acceptance_criteria)
                if story.notes:
                    sections.append(f"**Notes:** {story.notes}")
                sections.append("")

        return "\n".join(sections)

    def save(self, filename: str = "epics_and_stories.md") -> Path | None:
        if self.output_dir is None:
            return None
        self.output_dir.mkdir(parents=True, exist_ok=True)
        path = self.output_dir / filename
        path.write_text(self.render_markdown(), encoding="utf-8")
        return path
