from __future__ import annotations

import time
from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage

from core.logging import get_logger
from disciplines.ba.agents.analyst_agent import AnalystAgent
from disciplines.ba.agents.epic_planner_agent import EpicPlannerAgent
from disciplines.ba.agents.reviewer_agent import ReviewerAgent
from disciplines.ba.agents.story_writer_agent import StoryWriterAgent
from disciplines.ba.graphs.feature_breakdown.state import WorkflowState
from disciplines.ba.progress import emit_progress

log = get_logger(__name__)


def _trace_node(
    node: str,
    state: WorkflowState,
    run: Callable[[], WorkflowState],
) -> WorkflowState:
    log.info(
        "workflow.node.started",
        node=node,
        brief=state.get("feature_brief_path"),
    )
    emit_progress(node, "started")
    start = time.perf_counter()
    try:
        result = run()
    except Exception:
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        emit_progress(node, "failed", duration_ms=duration_ms)
        log.exception(
            "workflow.node.failed",
            node=node,
            duration_ms=duration_ms,
        )
        raise

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    details: dict[str, Any] = {"node": node, "duration_ms": duration_ms}
    meta: dict[str, Any] = {"duration_ms": duration_ms}
    if node == "load_brief":
        details["brief_chars"] = len(result.get("feature_brief_text", ""))
        meta["brief_chars"] = details["brief_chars"]
    elif node == "analyst":
        details["analysis_chars"] = len(result.get("analysis", ""))
        meta["analysis_chars"] = details["analysis_chars"]
    elif node == "reviewer":
        validation = result.get("validation", {})
        details["valid"] = validation.get("valid")
        details["issue_count"] = len(validation.get("issues", []))
        meta["valid"] = details["valid"]
        meta["issue_count"] = details["issue_count"]

    log.info("workflow.node.completed", **details)
    emit_progress(node, "completed", **meta)
    return result


def make_load_brief_node() -> Callable[[WorkflowState], WorkflowState]:
    def load_brief(state: WorkflowState) -> WorkflowState:
        def run() -> WorkflowState:
            from docx import Document

            brief_bytes = state.get("feature_brief_bytes")
            if brief_bytes:
                doc = Document(BytesIO(brief_bytes))
                label = state["feature_brief_path"]
                source = "bytes"
            else:
                path = Path(state["feature_brief_path"])
                doc = Document(path)
                label = str(path)
                source = "file"

            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            text = "\n".join(paragraphs)
            log.debug("workflow.brief.loaded", source=source, label=label)
            return {
                **state,
                "feature_brief_text": text,
                "messages": [HumanMessage(content=f"Feature brief loaded from {label}")],
            }

        return _trace_node("load_brief", state, run)

    return load_brief


def make_analyst_node(agent: AnalystAgent) -> Callable[[WorkflowState], WorkflowState]:
    def analyst_node(state: WorkflowState) -> WorkflowState:
        def run() -> WorkflowState:
            analysis = agent.run(state["feature_brief_text"])
            return {**state, "analysis": analysis, "messages": [AIMessage(content=analysis)]}

        return _trace_node("analyst", state, run)

    return analyst_node


def make_epic_planner_node(
    agent: EpicPlannerAgent,
) -> Callable[[WorkflowState], WorkflowState]:
    def epic_planner_node(state: WorkflowState) -> WorkflowState:
        def run() -> WorkflowState:
            content = agent.run(state["analysis"], state["feature_brief_text"])
            return {**state, "messages": [AIMessage(content=content)]}

        return _trace_node("epic_planner", state, run)

    return epic_planner_node


def make_story_writer_node(
    agent: StoryWriterAgent,
) -> Callable[[WorkflowState], WorkflowState]:
    def story_writer_node(state: WorkflowState) -> WorkflowState:
        def run() -> WorkflowState:
            content = agent.run(state["analysis"], state["feature_brief_text"])
            return {**state, "messages": [AIMessage(content=content)]}

        return _trace_node("story_writer", state, run)

    return story_writer_node


def make_reviewer_node(agent: ReviewerAgent) -> Callable[[WorkflowState], WorkflowState]:
    def reviewer_node(state: WorkflowState) -> WorkflowState:
        def run() -> WorkflowState:
            content, validation = agent.run(state["analysis"])
            return {
                **state,
                "validation": validation,
                "messages": [AIMessage(content=content)],
            }

        return _trace_node("reviewer", state, run)

    return reviewer_node
