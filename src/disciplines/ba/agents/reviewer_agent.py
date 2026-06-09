"""Format Reviewer agent."""

from __future__ import annotations

import time
from collections.abc import Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool

from core.logging import get_logger
from disciplines.ba.agents.tool_runner import run_tool_agent
from disciplines.ba.agents.work_item_store import WorkItemStore

log = get_logger(__name__)

REVIEWER_PROMPT = """You are a Format Reviewer agent with access to tools.

Review all generated epics and user stories for:
1. Consistent ID formats (EPIC-xxx, US-xxx-xx)
2. Every epic has at least one story
3. Stories reference valid epic IDs
4. Acceptance criteria are testable
5. Coverage of brief requirements (gaps only — do not rewrite items)

Use `validate_work_items` and `list_epics` / `list_stories` tools.
If issues are found, describe them clearly and which agent should fix them.
If valid, confirm the work is ready for export."""

AGENT_NAME = "reviewer"


class ReviewerAgent:
    """Validates work items and summarizes review results."""

    def __init__(
        self,
        llm: BaseChatModel,
        tools: Sequence[BaseTool],
        store: WorkItemStore,
    ) -> None:
        self._llm = llm
        self._tools = tools
        self._store = store

    def run(self, analysis: str) -> tuple[str, dict]:
        log.info(
            "agent.started",
            agent=AGENT_NAME,
            epic_count=len(self._store.epics),
            story_count=len(self._store.stories),
        )
        start = time.perf_counter()

        prompt = (
            "Call validate_work_items first. If valid, call export_markdown. "
            "Then summarize validation results and any gaps.\n\n"
            f"Analysis summary:\n{analysis[:2000]}"
        )
        content, _ = run_tool_agent(
            llm=self._llm,
            tools=self._tools,
            system_prompt=REVIEWER_PROMPT,
            user_prompt=prompt,
            max_iterations=6,
            agent_name=AGENT_NAME,
        )
        validation = self._store.validate()

        log.info(
            "agent.completed",
            agent=AGENT_NAME,
            valid=validation["valid"],
            issue_count=len(validation["issues"]),
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
        )
        if validation["issues"]:
            log.warning(
                "agent.validation_issues",
                agent=AGENT_NAME,
                issues=validation["issues"],
            )

        return content, validation
