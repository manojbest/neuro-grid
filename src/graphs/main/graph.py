"""Application workflow graph: classify → boq | unsupported → END."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from agents.classifier_agent import ClassifierAgent
from config import Settings
from graphs.base import CompiledGraph, GraphWorkflow
from graphs.main.nodes import (
    boq_node,
    make_classify_node,
    route_after_classify,
    unsupported_node,
)
from graphs.main.state import WorkFlowState


class WorkflowGraph(GraphWorkflow[WorkFlowState]):
    """Main app workflow."""

    def __init__(self) -> None:
        self._compiled: CompiledGraph | None = None
        self._classifier = ClassifierAgent()

    def init(self, settings: Settings) -> None:
        """Configure agents; call before ``build`` when using settings-backed behavior."""
        self._compiled = None
        self._classifier.init(settings)

    def build(self, state: WorkFlowState) -> CompiledGraph:
        if self._compiled is not None:
            return self._compiled

        graph = StateGraph(WorkFlowState)
        graph.add_node("classify", make_classify_node(self._classifier))
        graph.add_node("boq", boq_node)
        graph.add_node("unsupported", unsupported_node)
        graph.add_edge(START, "classify")
        graph.add_conditional_edges(
            "classify",
            route_after_classify,
            {"boq": "boq", "unsupported": "unsupported"},
        )
        graph.add_edge("boq", END)
        graph.add_edge("unsupported", END)
        self._compiled = graph.compile()
        return self._compiled

    def run(self, state: WorkFlowState) -> WorkFlowState:
        return self.build(state).invoke(state)

    async def arun(self, state: WorkFlowState) -> WorkFlowState:
        return await self.build(state).ainvoke(state)

    def run_user_input(self, user_input: str) -> WorkFlowState:
        return self.run({"user_input": user_input})
