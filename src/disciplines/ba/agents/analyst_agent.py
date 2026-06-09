"""Business Analyst agent."""

from __future__ import annotations

import time
from collections.abc import Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool

from core.logging import get_logger
from disciplines.ba.agents.tool_runner import run_tool_agent

log = get_logger(__name__)

ANALYST_PROMPT = """You are a Business Analyst agent.

Your job is to read the feature brief and produce a structured analysis that downstream agents
will use to create Epics and User Stories.

Extract and summarize:
1. Problem statement and user pain points
2. Core use cases (~80% coverage) vs edge cases
3. Key actors (instructor, student, admin, etc.)
4. Functional requirements (numbered)
5. Non-functional requirements and constraints
6. Success criteria and failure modes
7. Dependencies, risks, and out-of-scope items

Be specific and cite details from the brief. Do not invent requirements not supported by the brief.
Output a clear, structured analysis in markdown."""

AGENT_NAME = "analyst"


class AnalystAgent:
    """Analyzes a feature brief and produces structured analysis for downstream agents."""

    def __init__(self, llm: BaseChatModel, tools: Sequence[BaseTool]) -> None:
        self._llm = llm
        self._tools = tools

    def run(self, feature_brief_text: str) -> str:
        log.info(
            "agent.started",
            agent=AGENT_NAME,
            brief_chars=len(feature_brief_text),
        )
        start = time.perf_counter()

        prompt = (
            "Analyze this feature brief and produce a structured analysis for epic planning.\n\n"
            f"Feature Brief:\n{feature_brief_text}"
        )
        analysis, _ = run_tool_agent(
            llm=self._llm,
            tools=self._tools,
            system_prompt=ANALYST_PROMPT,
            user_prompt=prompt,
            max_iterations=4,
            agent_name=AGENT_NAME,
        )

        log.info(
            "agent.completed",
            agent=AGENT_NAME,
            analysis_chars=len(analysis),
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
        )
        return analysis
