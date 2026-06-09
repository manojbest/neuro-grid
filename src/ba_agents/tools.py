"""LangChain tools bound to the shared WorkItemStore."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from docx import Document
from langchain_core.tools import tool

from ba_agents.models import Epic, UserStory, WorkItemStore


def build_tools(store: WorkItemStore):
    """Create tool callables scoped to a single workflow run."""

    @tool
    def read_feature_brief(
        file_path: Annotated[str, "Path to the .docx feature brief"],
    ) -> str:
        """Read and return the full text of a feature brief Word document."""
        path = Path(file_path)
        if not path.exists():
            return f"Error: file not found at {path}"

        doc = Document(path)
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        table_text: list[str] = []
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    table_text.append(" | ".join(cells))

        parts = ["\n".join(paragraphs)]
        if table_text:
            parts.append("\n--- Tables ---\n" + "\n".join(table_text))
        return "\n\n".join(parts)

    @tool
    def save_epic(
        epic_id: Annotated[str, "Epic ID like EPIC-001"],
        title: Annotated[str, "Short epic title"],
        goal: Annotated[str, "What this epic achieves"],
        business_value: Annotated[str, "Why this matters to users/business"],
        scope: Annotated[str, "What is included in this epic"],
        success_metrics: Annotated[list[str], "Measurable success criteria"],
        dependencies: Annotated[list[str], "External dependencies"] | None = None,
        out_of_scope: Annotated[list[str], "Explicitly excluded items"] | None = None,
    ) -> str:
        """Save a structured Epic to the work item store."""
        epic = Epic(
            epic_id=epic_id,
            title=title,
            goal=goal,
            business_value=business_value,
            scope=scope,
            success_metrics=success_metrics,
            dependencies=dependencies or [],
            out_of_scope=out_of_scope or [],
        )
        try:
            return store.add_epic(epic)
        except ValueError as exc:
            return f"Error: {exc}"

    @tool
    def save_user_story(
        story_id: Annotated[str, "Story ID like US-001-01"],
        epic_id: Annotated[str, "Parent epic ID"],
        title: Annotated[str, "Short story title"],
        role: Annotated[str, "User role, e.g. instructor"],
        action: Annotated[str, "Desired action"],
        benefit: Annotated[str, "Business/user benefit"],
        priority: Annotated[str, "Must Have | Should Have | Could Have | Won't Have"],
        acceptance_criteria: Annotated[list[str], "Testable acceptance criteria"],
        notes: Annotated[str, "Optional implementation notes"] = "",
    ) -> str:
        """Save a structured User Story linked to an Epic."""
        story = UserStory(
            story_id=story_id,
            epic_id=epic_id,
            title=title,
            role=role,
            action=action,
            benefit=benefit,
            priority=priority,  # type: ignore[arg-type]
            acceptance_criteria=acceptance_criteria,
            notes=notes,
        )
        try:
            return store.add_story(story)
        except ValueError as exc:
            return f"Error: {exc}"

    @tool
    def list_epics() -> list[dict]:
        """List all saved epics."""
        return store.list_epics()

    @tool
    def list_stories(
        epic_id: Annotated[str | None, "Filter by epic ID, or omit for all"] = None,
    ) -> list[dict]:
        """List saved user stories, optionally filtered by epic."""
        return store.list_stories(epic_id=epic_id)

    @tool
    def validate_work_items() -> dict:
        """Validate epic/story format consistency and completeness."""
        return store.validate()

    @tool
    def export_markdown(
        filename: Annotated[str, "Output filename"] = "epics_and_stories.md",
    ) -> str:
        """Export all work items to a markdown file."""
        path = store.save(filename)
        if path is None:
            return "Markdown rendered in memory; included in API response."
        return f"Exported to {path}"

    return [
        read_feature_brief,
        save_epic,
        save_user_story,
        list_epics,
        list_stories,
        validate_work_items,
        export_markdown,
    ]
