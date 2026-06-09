"""User Story Writer agent."""

from __future__ import annotations

import time
from collections.abc import Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool

from core.logging import get_logger
from disciplines.ba.agents.tool_runner import run_tool_agent
from disciplines.ba.agents.work_item_store import WorkItemStore

log = get_logger(__name__)

STORY_WRITER_PROMPT = """You are a User Story Writer agent with access to tools.

Given the feature brief analysis and existing epics, write detailed user stories for EACH epic.
You MUST use `save_user_story` for every story. Do not output stories only in prose.

Story ID format: US-001-01, US-001-02 (epic number + sequence within epic).
Each story needs: epic_id, title, role, action, benefit, priority, acceptance_criteria (2+ items).

Use Given/When/Then format for acceptance criteria where possible.
Cover happy paths, edge cases, and error handling mentioned in the brief.
Aim for 3-6 stories per epic depending on complexity.

Call `list_stories` per epic and `list_epics` when done to verify coverage."""

AGENT_NAME = "story_writer"


class StoryWriterAgent:
    """Writes user stories per epic and persists them via tools."""

    def __init__(
        self,
        llm: BaseChatModel,
        tools: Sequence[BaseTool],
        store: WorkItemStore,
    ) -> None:
        self._llm = llm
        self._tools = tools
        self._store = store

    def run(self, analysis: str, feature_brief_text: str) -> str:
        epics = self._store.list_epics()
        log.info(
            "agent.started",
            agent=AGENT_NAME,
            epic_count=len(epics),
            analysis_chars=len(analysis),
        )
        start = time.perf_counter()

        prompt = (
            "Write 3-6 user stories per epic. You MUST call save_user_story for each story, "
            "then call list_stories to confirm.\n\n"
            f"Analysis:\n{analysis}\n\n"
            f"Epics:\n{epics}\n\n"
            f"Original Brief (reference):\n{feature_brief_text}"
        )
        content, _ = run_tool_agent(
            llm=self._llm,
            tools=self._tools,
            system_prompt=STORY_WRITER_PROMPT,
            user_prompt=prompt,
            max_iterations=20,
            agent_name=AGENT_NAME,
        )

        if not self._store.stories and self._store.epics:
            log.warning("agent.retry", agent=AGENT_NAME, reason="no_stories_saved")
            retry_prompt = (
                "No stories were saved. Call save_user_story now for each epic. "
                "Do not respond with prose — only tool calls.\n\n"
                f"Epics:\n{epics}"
            )
            content, _ = run_tool_agent(
                llm=self._llm,
                tools=self._tools,
                system_prompt=STORY_WRITER_PROMPT,
                user_prompt=retry_prompt,
                max_iterations=20,
                agent_name=AGENT_NAME,
            )

        log.info(
            "agent.completed",
            agent=AGENT_NAME,
            story_count=len(self._store.stories),
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
        )
        return content
