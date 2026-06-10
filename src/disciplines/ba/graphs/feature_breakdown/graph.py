"""Feature breakdown workflow graph."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from langchain.chat_models import init_chat_model
from langgraph.graph import END, START, StateGraph

from core.logging import get_logger
from disciplines.ba.agents.analyst_agent import AnalystAgent
from disciplines.ba.agents.epic_planner_agent import EpicPlannerAgent
from disciplines.ba.agents.reviewer_agent import ReviewerAgent
from disciplines.ba.agents.story_writer_agent import StoryWriterAgent
from disciplines.ba.agents.work_item_store import WorkItemStore
from disciplines.ba.graphs.feature_breakdown.nodes import (
    make_analyst_node,
    make_epic_planner_node,
    make_load_brief_node,
    make_reviewer_node,
    make_story_writer_node,
)
from disciplines.ba.graphs.feature_breakdown.state import WorkflowState
from disciplines.ba.progress import ProgressCallback, reset_progress_callback, set_progress_callback
from disciplines.ba.tools import build_tools

log = get_logger(__name__)

StreamEvent = tuple[str, dict[str, Any]]


def build_workflow(
    store: WorkItemStore,
    chat_model: str = "ollama:llama3.1:8b",
    temperature: float = 0.2,
    groq_api_key: str | None = None,
):
    """Build a 4-agent sequential pipeline: Analyst → Epic Planner → Story Writer → Reviewer."""
    model_kwargs: dict[str, object] = {"temperature": temperature}
    if chat_model.startswith("groq:") and groq_api_key:
        model_kwargs["api_key"] = groq_api_key
    llm = init_chat_model(chat_model, **model_kwargs)
    all_tools = build_tools(store)

    analyst_tools = [t for t in all_tools if t.name == "read_feature_brief"]
    epic_tools = [t for t in all_tools if t.name in {"save_epic", "list_epics"}]
    story_tool_names = {"save_user_story", "list_stories", "list_epics"}
    story_tools = [t for t in all_tools if t.name in story_tool_names]
    reviewer_tool_names = {
        "validate_work_items",
        "list_epics",
        "list_stories",
        "export_markdown",
    }
    reviewer_tools = [t for t in all_tools if t.name in reviewer_tool_names]

    graph = StateGraph(WorkflowState)
    graph.add_node("load_brief", make_load_brief_node())
    graph.add_node("analyst", make_analyst_node(AnalystAgent(llm, analyst_tools)))
    graph.add_node(
        "epic_planner",
        make_epic_planner_node(EpicPlannerAgent(llm, epic_tools, store)),
    )
    graph.add_node(
        "story_writer",
        make_story_writer_node(StoryWriterAgent(llm, story_tools, store)),
    )
    graph.add_node(
        "reviewer",
        make_reviewer_node(ReviewerAgent(llm, reviewer_tools, store)),
    )

    graph.add_edge(START, "load_brief")
    graph.add_edge("load_brief", "analyst")
    graph.add_edge("analyst", "epic_planner")
    graph.add_edge("epic_planner", "story_writer")
    graph.add_edge("story_writer", "reviewer")
    graph.add_edge("reviewer", END)

    return graph.compile()


def _build_initial_state(
    feature_brief_path: str | Path,
    feature_brief_bytes: bytes | None,
) -> WorkflowState:
    initial_state: WorkflowState = {
        "feature_brief_path": str(feature_brief_path),
        "feature_brief_text": "",
        "analysis": "",
        "validation": {},
        "messages": [],
    }
    if feature_brief_bytes is not None:
        initial_state["feature_brief_bytes"] = feature_brief_bytes
    return initial_state


def _build_result(store: WorkItemStore, final_state: WorkflowState) -> dict[str, Any]:
    validation = final_state.get("validation", {})
    return {
        "analysis": final_state.get("analysis", ""),
        "validation": validation,
        "epics": store.list_epics(),
        "stories": store.list_stories(),
        "markdown": store.render_markdown(),
        "store": store,
    }


def stream_workflow(
    feature_brief_path: str | Path = "",
    chat_model: str = "ollama:llama3.1:8b",
    feature_brief_bytes: bytes | None = None,
    groq_api_key: str | None = None,
    on_progress: ProgressCallback | None = None,
) -> dict[str, Any]:
    """Run the pipeline via LangGraph stream() and return the final workflow result."""
    log.info(
        "workflow.started",
        discipline="ba",
        workflow="feature_breakdown",
        brief=str(feature_brief_path),
        chat_model=chat_model,
        input_source="bytes" if feature_brief_bytes is not None else "file",
    )
    start = time.perf_counter()

    store = WorkItemStore()
    workflow = build_workflow(
        store=store,
        chat_model=chat_model,
        groq_api_key=groq_api_key,
    )
    initial_state = _build_initial_state(feature_brief_path, feature_brief_bytes)

    token = set_progress_callback(on_progress)
    final_state: WorkflowState = initial_state
    try:
        for state in workflow.stream(initial_state, stream_mode="values"):
            final_state = state
    finally:
        reset_progress_callback(token)

    result = _build_result(store, final_state)
    validation = result["validation"]
    log.info(
        "workflow.completed",
        discipline="ba",
        workflow="feature_breakdown",
        duration_ms=round((time.perf_counter() - start) * 1000, 2),
        epic_count=len(result["epics"]),
        story_count=len(result["stories"]),
        valid=validation.get("valid"),
        issue_count=len(validation.get("issues", [])),
        markdown_chars=len(result["markdown"]),
    )
    return result


def run_workflow(
    feature_brief_path: str | Path = "",
    chat_model: str = "ollama:llama3.1:8b",
    feature_brief_bytes: bytes | None = None,
    groq_api_key: str | None = None,
) -> dict[str, Any]:
    """Run the full multi-agent pipeline and return final state."""
    return stream_workflow(
        feature_brief_path=feature_brief_path,
        chat_model=chat_model,
        feature_brief_bytes=feature_brief_bytes,
        groq_api_key=groq_api_key,
    )


async def astream_workflow(
    feature_brief_path: str | Path = "",
    chat_model: str = "ollama:llama3.1:8b",
    feature_brief_bytes: bytes | None = None,
    groq_api_key: str | None = None,
) -> AsyncIterator[StreamEvent]:
    """Yield progress events during execution, then the final workflow result."""
    queue: asyncio.Queue[StreamEvent | None] = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def on_progress(event: dict[str, Any]) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, ("progress", event))

    async def run() -> None:
        try:
            result = await asyncio.to_thread(
                stream_workflow,
                feature_brief_path=feature_brief_path,
                chat_model=chat_model,
                feature_brief_bytes=feature_brief_bytes,
                groq_api_key=groq_api_key,
                on_progress=on_progress,
            )
            await queue.put(("result", result))
        except Exception as exc:
            log.exception("workflow.stream.failed")
            await queue.put(("error", {"detail": str(exc)}))
        finally:
            await queue.put(None)

    task = asyncio.create_task(run())
    try:
        while True:
            item = await queue.get()
            if item is None:
                break
            yield item
    finally:
        await task
