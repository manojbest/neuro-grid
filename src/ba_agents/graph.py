"""LangGraph multi-agent workflow using local Ollama with tool calls."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Annotated, TypedDict

from typing_extensions import NotRequired

from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from ba_agents.agent_runner import run_tool_agent
from ba_agents.models import WorkItemStore
from ba_agents.prompts import (
    ANALYST_PROMPT,
    EPIC_PLANNER_PROMPT,
    REVIEWER_PROMPT,
    STORY_WRITER_PROMPT,
)
from ba_agents.tools import build_tools


class WorkflowState(TypedDict):
    feature_brief_path: str
    feature_brief_bytes: NotRequired[bytes]
    feature_brief_text: str
    analysis: str
    validation: dict
    output_path: str
    messages: Annotated[list[BaseMessage], add_messages]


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
    story_tools = [t for t in all_tools if t.name in {"save_user_story", "list_stories", "list_epics"}]
    reviewer_tools = [
        t for t in all_tools if t.name in {"validate_work_items", "list_epics", "list_stories", "export_markdown"}
    ]

    def load_brief(state: WorkflowState) -> WorkflowState:
        from docx import Document

        brief_bytes = state.get("feature_brief_bytes")
        if brief_bytes:
            doc = Document(BytesIO(brief_bytes))
            label = state["feature_brief_path"]
        else:
            path = Path(state["feature_brief_path"])
            doc = Document(path)
            label = str(path)

        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        text = "\n".join(paragraphs)
        return {
            **state,
            "feature_brief_text": text,
            "messages": [HumanMessage(content=f"Feature brief loaded from {label}")],
        }

    def run_analyst(state: WorkflowState) -> WorkflowState:
        prompt = (
            "Analyze this feature brief and produce a structured analysis for epic planning.\n\n"
            f"Feature Brief:\n{state['feature_brief_text']}"
        )
        analysis, _ = run_tool_agent(
            llm=llm,
            tools=analyst_tools,
            system_prompt=ANALYST_PROMPT,
            user_prompt=prompt,
            max_iterations=4,
        )
        return {**state, "analysis": analysis, "messages": [AIMessage(content=analysis)]}

    def run_epic_planner(state: WorkflowState) -> WorkflowState:
        prompt = (
            "Create 2-4 epics from this analysis. You MUST call save_epic once per epic, "
            "then call list_epics to confirm.\n\n"
            f"Analysis:\n{state['analysis']}\n\n"
            f"Original Brief (reference):\n{state['feature_brief_text']}"
        )
        content, _ = run_tool_agent(
            llm=llm,
            tools=epic_tools,
            system_prompt=EPIC_PLANNER_PROMPT,
            user_prompt=prompt,
            max_iterations=12,
        )

        if not store.epics:
            retry_prompt = (
                "No epics were saved. Call save_epic now for each epic. "
                "Do not respond with prose — only tool calls.\n\n"
                f"Analysis:\n{state['analysis']}"
            )
            content, _ = run_tool_agent(
                llm=llm,
                tools=epic_tools,
                system_prompt=EPIC_PLANNER_PROMPT,
                user_prompt=retry_prompt,
                max_iterations=12,
            )

        return {**state, "messages": [AIMessage(content=content)]}

    def run_story_writer(state: WorkflowState) -> WorkflowState:
        epics = store.list_epics()
        prompt = (
            "Write 3-6 user stories per epic. You MUST call save_user_story for each story, "
            "then call list_stories to confirm.\n\n"
            f"Analysis:\n{state['analysis']}\n\n"
            f"Epics:\n{epics}\n\n"
            f"Original Brief (reference):\n{state['feature_brief_text']}"
        )
        content, _ = run_tool_agent(
            llm=llm,
            tools=story_tools,
            system_prompt=STORY_WRITER_PROMPT,
            user_prompt=prompt,
            max_iterations=20,
        )

        if not store.stories and store.epics:
            retry_prompt = (
                "No stories were saved. Call save_user_story now for each epic. "
                "Do not respond with prose — only tool calls.\n\n"
                f"Epics:\n{epics}"
            )
            content, _ = run_tool_agent(
                llm=llm,
                tools=story_tools,
                system_prompt=STORY_WRITER_PROMPT,
                user_prompt=retry_prompt,
                max_iterations=20,
            )

        return {**state, "messages": [AIMessage(content=content)]}

    def run_reviewer(state: WorkflowState) -> WorkflowState:
        prompt = (
            "Call validate_work_items first. If valid, call export_markdown. "
            "Then summarize validation results and any gaps.\n\n"
            f"Analysis summary:\n{state['analysis'][:2000]}"
        )
        content, _ = run_tool_agent(
            llm=llm,
            tools=reviewer_tools,
            system_prompt=REVIEWER_PROMPT,
            user_prompt=prompt,
            max_iterations=6,
        )
        validation = store.validate()
        output_path = ""
        if validation["valid"]:
            saved = store.save()
            if saved is not None:
                output_path = str(saved)
        return {
            **state,
            "validation": validation,
            "output_path": output_path,
            "messages": [AIMessage(content=content)],
        }

    graph = StateGraph(WorkflowState)
    graph.add_node("load_brief", load_brief)
    graph.add_node("analyst", run_analyst)
    graph.add_node("epic_planner", run_epic_planner)
    graph.add_node("story_writer", run_story_writer)
    graph.add_node("reviewer", run_reviewer)

    graph.add_edge(START, "load_brief")
    graph.add_edge("load_brief", "analyst")
    graph.add_edge("analyst", "epic_planner")
    graph.add_edge("epic_planner", "story_writer")
    graph.add_edge("story_writer", "reviewer")
    graph.add_edge("reviewer", END)

    return graph.compile()


def run_workflow(
    feature_brief_path: str | Path = "",
    output_dir: str | Path | None = None,
    chat_model: str = "ollama:llama3.1:8b",
    feature_brief_bytes: bytes | None = None,
    groq_api_key: str | None = None,
) -> dict:
    """Run the full multi-agent pipeline and return final state."""
    store = WorkItemStore(output_dir=Path(output_dir) if output_dir is not None else None)
    workflow = build_workflow(
        store=store,
        chat_model=chat_model,
        groq_api_key=groq_api_key,
    )

    initial_state: WorkflowState = {
        "feature_brief_path": str(feature_brief_path),
        "feature_brief_text": "",
        "analysis": "",
        "validation": {},
        "output_path": "",
        "messages": [],
    }
    if feature_brief_bytes is not None:
        initial_state["feature_brief_bytes"] = feature_brief_bytes

    final_state = workflow.invoke(initial_state)
    return {
        "analysis": final_state.get("analysis", ""),
        "validation": final_state.get("validation", {}),
        "output_path": final_state.get("output_path", ""),
        "epics": store.list_epics(),
        "stories": store.list_stories(),
        "markdown": store.render_markdown(),
        "store": store,
    }
