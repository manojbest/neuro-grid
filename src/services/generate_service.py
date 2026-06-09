"""Stub epic & user story generation (real pipeline to be added later)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from schemas.generate import (
    Epic,
    FeatureBreakdownResponse,
    GenerateResponse,
    GenerateType,
    UserStory,
    ValidationResult,
)

GenerateHandler = Callable[[str, bytes], Awaitable[GenerateResponse]]


class GenerateService:
    """Returns placeholder workflow output until the agent pipeline is wired up."""

    ALLOWED_EXTENSIONS = {".docx"}

    def __init__(self) -> None:
        self._handlers: dict[GenerateType, GenerateHandler] = {
            GenerateType.FEATURE_BREAKDOWN: self._generate_feature_breakdown,
        }

    async def generate(
        self,
        filename: str,
        content: bytes,
        generate_type: GenerateType,
    ) -> GenerateResponse:
        self._validate_upload(filename, content)

        handler = self._handlers.get(generate_type)
        if handler is None:
            msg = f"Unsupported generate type: {generate_type}"
            raise ValueError(msg)

        return await handler(filename, content)

    async def _generate_feature_breakdown(
        self, filename: str, _content: bytes
    ) -> FeatureBreakdownResponse:
        epics = self._stub_epics()
        stories = self._stub_stories()
        validation = ValidationResult(
            valid=True,
            epic_count=len(epics),
            story_count=len(stories),
            issues=[],
        )
        markdown = self._stub_markdown(epics, stories)
        analysis = self._stub_analysis(filename)

        return FeatureBreakdownResponse(
            analysis=analysis,
            epics=epics,
            stories=stories,
            validation=validation,
            output_path="",
            markdown=markdown,
        )

    def _validate_upload(self, filename: str, content: bytes) -> None:
        if not filename.lower().endswith(".docx"):
            msg = "Only .docx feature briefs are supported."
            raise ValueError(msg)
        if not content:
            msg = "Uploaded file is empty."
            raise ValueError(msg)

    def _stub_analysis(self, filename: str) -> str:
        return f"""# Requirements Analysis (stub)

> Generated from `{filename}`. Agent pipeline not yet implemented.

## Functional
- Upload accepted; brief parsing will run in a future release.
- Epic and user story generation will use the Analyst → Epic Planner → Story Writer flow.

## Non-functional
- Target runtime: ~2–3 minutes once Ollama agents are connected.

## Open questions
- Replace this stub with real analyst output from the feature brief.
"""

    def _stub_epics(self) -> list[Epic]:
        return [
            Epic(
                epic_id="EPIC-001",
                title="Create Multiple Variations",
                goal="Allow instructors to create and manage content variations.",
                business_value="Reduces duplicate authoring effort across similar offerings.",
                scope="Variation creation, listing, and basic metadata.",
                success_metrics=["Instructors can create a variation in under 2 minutes"],
                dependencies=[],
                out_of_scope=["Bulk import from external CMS"],
            ),
            Epic(
                epic_id="EPIC-002",
                title="Publish Variations",
                goal="Make approved variations available to learners.",
                business_value="Ensures learners see consistent, approved content.",
                scope="Review workflow and publish action.",
                success_metrics=["Published variations appear within 30 seconds"],
                dependencies=["EPIC-001"],
                out_of_scope=["Scheduled publishing"],
            ),
        ]

    def _stub_stories(self) -> list[UserStory]:
        return [
            UserStory(
                story_id="US-001-01",
                epic_id="EPIC-001",
                title="Create a new variation",
                role="instructor",
                action="create a new variation from an existing course",
                benefit="I can tailor content without rebuilding from scratch",
                priority="Must Have",
                acceptance_criteria=[
                    (
                        "Given an existing course, when I choose Create Variation, "
                        "then a draft variation is created"
                    ),
                    (
                        "Given a draft variation, when I save it, "
                        "then it appears in my variations list"
                    ),
                ],
            ),
            UserStory(
                story_id="US-001-02",
                epic_id="EPIC-001",
                title="List my variations",
                role="instructor",
                action="view all variations for a course",
                benefit="I can find and manage related content quickly",
                priority="Should Have",
                acceptance_criteria=[
                    (
                        "Given a course with variations, when I open Variations, "
                        "then all variations are listed"
                    ),
                    (
                        "Given the variations list, when I select one, "
                        "then I see its metadata and status"
                    ),
                ],
            ),
            UserStory(
                story_id="US-002-01",
                epic_id="EPIC-002",
                title="Publish an approved variation",
                role="instructor",
                action="publish a variation that passed review",
                benefit="learners receive the updated content",
                priority="Must Have",
                acceptance_criteria=[
                    (
                        "Given an approved variation, when I click Publish, "
                        "then it becomes live for learners"
                    ),
                    (
                        "Given a live variation, when a learner opens the course, "
                        "then they see the published version"
                    ),
                ],
            ),
            UserStory(
                story_id="US-002-02",
                epic_id="EPIC-002",
                title="Unpublish a variation",
                role="instructor",
                action="unpublish a live variation",
                benefit="I can remove content that should no longer be visible",
                priority="Could Have",
                acceptance_criteria=[
                    (
                        "Given a published variation, when I unpublish it, "
                        "then learners no longer see it"
                    ),
                    (
                        "Given an unpublished variation, when I view its status, "
                        "then it shows as draft"
                    ),
                ],
            ),
        ]

    def _stub_markdown(self, epics: list[Epic], stories: list[UserStory]) -> str:
        lines = ["# Epic & User Story Export (stub)", ""]
        for epic in epics:
            lines.append(f"## {epic.epic_id}: {epic.title}")
            lines.append(f"**Goal:** {epic.goal}")
            lines.append("")
            epic_stories = [s for s in stories if s.epic_id == epic.epic_id]
            for story in epic_stories:
                lines.append(f"### {story.story_id}: {story.title}")
                lines.append(
                    f"As a **{story.role}**, I want to {story.action}, "
                    f"so that {story.benefit}."
                )
                lines.append(f"**Priority:** {story.priority}")
                lines.append("**Acceptance criteria:**")
                lines.extend(f"- {criterion}" for criterion in story.acceptance_criteria)
                lines.append("")
        return "\n".join(lines)
