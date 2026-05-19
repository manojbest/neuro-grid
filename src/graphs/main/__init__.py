from __future__ import annotations

from config import Settings
from graphs.main.graph import WorkflowGraph
from graphs.main.state import WorkFlowState

__all__ = ["WorkFlowState", "WorkflowGraph", "run_workflow"]


def run_workflow(user_input: str, settings: Settings | None = None) -> WorkFlowState:
    """Run the main workflow for a single user message."""
    from config import get_settings

    workflow = WorkflowGraph()
    workflow.init(settings or get_settings())
    return workflow.run_user_input(user_input)
