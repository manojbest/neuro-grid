"""Epic Planner agent."""

from __future__ import annotations

import time
from collections.abc import Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool

from core.logging import get_logger
from disciplines.ba.agents.tool_runner import run_tool_agent
from disciplines.ba.agents.work_item_store import WorkItemStore

log = get_logger(__name__)

EPIC_PLANNER_PROMPT = """You are an Epic Planner agent with access to tools.

Given the feature brief analysis, decompose the work into 2-5 logical Epics.
Each Epic must represent a cohesive body of work that can be delivered incrementally.

You MUST use the `save_epic` tool to persist every epic. Do not output epics only in prose.

Epic ID format: EPIC-001, EPIC-002, etc.
Each epic needs: title, goal, business_value, scope, success_metrics (list),
dependencies, out_of_scope.

Guidelines:
- Group related instructor flows together
- Separate student-facing behavior from instructor authoring
- Include validation/warning behavior where relevant
- Call `list_epics` when done to confirm all epics were saved"""

AGENT_NAME = "epic_planner"


class EpicPlannerAgent:
    """Decomposes analysis into epics and persists them via tools."""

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
        log.info(
            "agent.started",
            agent=AGENT_NAME,
            analysis_chars=len(analysis),
        )
        start = time.perf_counter()

        prompt = (
            "Create 2-4 epics from this analysis. You MUST call save_epic once per epic, "
            "then call list_epics to confirm.\n\n"
            f"Analysis:\n{analysis}\n\n"
            f"Original Brief (reference):\n{feature_brief_text}"
        )
        content, _ = run_tool_agent(
            llm=self._llm,
            tools=self._tools,
            system_prompt=EPIC_PLANNER_PROMPT,
            user_prompt=prompt,
            max_iterations=12,
            agent_name=AGENT_NAME,
        )

        if not self._store.epics:
            log.warning("agent.retry", agent=AGENT_NAME, reason="no_epics_saved")
            retry_prompt = (
                "No epics were saved. Call save_epic now for each epic. "
                "Do not respond with prose — only tool calls.\n\n"
                f"Analysis:\n{analysis}"
            )
            content, _ = run_tool_agent(
                llm=self._llm,
                tools=self._tools,
                system_prompt=EPIC_PLANNER_PROMPT,
                user_prompt=retry_prompt,
                max_iterations=12,
                agent_name=AGENT_NAME,
            )

        log.info(
            "agent.completed",
            agent=AGENT_NAME,
            epic_count=len(self._store.epics),
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
        )
        return content
